import unittest
import json
import secrets
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from backend.app import app
from backend.services.db_service import get_db, check_and_expire_orders

load_dotenv()

app.config['TESTING'] = True
app.config['RATELIMIT_ENABLED'] = False
db = get_db()

class QuickDropConcurrencyIdempotencyTestCase(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()

    def setUp(self):
        if db is not None:
            db["users"].delete_many({})
            db["orders"].delete_many({})
            db["feedbacks"].delete_many({})
            db["orderhistories"].delete_many({})
            db["payments"].delete_many({})

    def test_01_duplicate_signup_phone_rejected(self):
        """Test duplicate signup requests with same phone number are rejected"""
        phone = "9876543210"
        res1 = self.client.post("/api/auth/signup", json={
            "phone": phone,
            "name": "User One",
            "password": "password123",
            "role": "SENDER"
        })
        self.assertEqual(res1.status_code, 201)

        res2 = self.client.post("/api/auth/signup", json={
            "phone": phone,
            "name": "User Two",
            "password": "password123",
            "role": "SENDER"
        })
        self.assertEqual(res2.status_code, 400)
        self.assertIn("already exists", res2.get_json().get("error", "").lower())

    def test_02_order_creation_idempotency_key(self):
        """Test retried order creation with same idempotency key returns existing order"""
        res = self.client.post("/api/auth/signup", json={
            "phone": "9812345678",
            "name": "Idempotent Sender",
            "password": "password123",
            "role": "SENDER"
        })
        token = res.get_json().get("token")
        headers = {"Authorization": f"Bearer {token}", "X-Idempotency-Key": "test-key-uuid-123"}

        payload = {
            "receiver_phone": "9988776655",
            "pickup_address": "123 Main St",
            "delivery_address": "456 Market St",
            "item_description": "Documents"
        }

        res1 = self.client.post("/api/orders", headers=headers, json=payload)
        self.assertEqual(res1.status_code, 201)
        data1 = res1.get_json()
        order_id_1 = data1["order_id"]

        # Retry with same idempotency key
        res2 = self.client.post("/api/orders", headers=headers, json=payload)
        self.assertEqual(res2.status_code, 200)
        data2 = res2.get_json()
        order_id_2 = data2["order_id"]
        self.assertEqual(order_id_1, order_id_2)
        self.assertIn("already exists", data2.get("message", ""))

        # Different idempotency key creates a separate order
        headers_different = {"Authorization": f"Bearer {token}", "X-Idempotency-Key": "test-key-uuid-456"}
        res3 = self.client.post("/api/orders", headers=headers_different, json=payload)
        self.assertEqual(res3.status_code, 201)
        order_id_3 = res3.get_json()["order_id"]
        self.assertNotEqual(order_id_1, order_id_3)

    def test_03_duplicate_feedback_submission_rejected(self):
        """Test user can submit feedback only once per order, database level uniqueness"""
        # Signup sender & partner
        res_s = self.client.post("/api/auth/signup", json={
            "phone": "9800000001",
            "name": "Feedback Sender",
            "password": "password123",
            "role": "SENDER"
        })
        sender_token = res_s.get_json()["token"]

        res_p = self.client.post("/api/auth/signup", json={
            "phone": "9100000002",
            "name": "Feedback Partner",
            "password": "password123",
            "role": "PARTNER"
        })
        partner_token = res_p.get_json()["token"]

        # Create order
        order_res = self.client.post("/api/orders",
            headers={"Authorization": f"Bearer {sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St"
            }
        )
        order_data = order_res.get_json()
        order_id = order_data["order_id"]
        pickup_otp = order_data["pickup_otp"]

        # Pay order
        self.client.post(f"/api/orders/{order_id}/pay", headers={"Authorization": f"Bearer {sender_token}"})

        # Accept order
        self.client.post("/api/delivery/accept", headers={"Authorization": f"Bearer {partner_token}"}, json={"order_id": order_id})

        self.assertEqual(self.client.post("/api/delivery/arrived-pickup", headers={"Authorization": f"Bearer {partner_token}"}, json={"order_id": order_id}).status_code, 200)
        # Verify pickup
        self.assertEqual(self.client.post("/api/delivery/verify-pickup", headers={"Authorization": f"Bearer {partner_token}"}, json={"order_id": order_id, "otp": pickup_otp}).status_code, 200)

        self.assertEqual(self.client.post("/api/delivery/arrived-destination", headers={"Authorization": f"Bearer {partner_token}"}, json={"order_id": order_id}).status_code, 200)
        delivery_otp = self.client.get(f"/api/orders/{order_id}/otps", headers={"Authorization": f"Bearer {sender_token}"}).get_json()["delivery_otp"]
        deliver_res = self.client.post("/api/delivery/verify-delivery", headers={"Authorization": f"Bearer {partner_token}"}, json={"order_id": order_id, "otp": delivery_otp})
        self.assertEqual(deliver_res.status_code, 200)

        # Submit feedback first time
        fb_res1 = self.client.post("/api/feedbacks",
            headers={"Authorization": f"Bearer {sender_token}"},
            json={"order_id": order_id, "rating": 5.0, "comment": "Great service!"}
        )
        self.assertEqual(fb_res1.status_code, 201)

        # Submit feedback second time (duplicate)
        fb_res2 = self.client.post("/api/feedbacks",
            headers={"Authorization": f"Bearer {sender_token}"},
            json={"order_id": order_id, "rating": 4.0, "comment": "Duplicate review"}
        )
        self.assertEqual(fb_res2.status_code, 400)
        self.assertIn("already submitted", fb_res2.get_json().get("error", "").lower())

    def test_04_repeated_status_transitions_idempotent(self):
        """Test repeated arrived_pickup, verify_pickup, verify_delivery requests are idempotent"""
        res_s = self.client.post("/api/auth/signup", json={"phone": "9811112222", "name": "S", "password": "p", "role": "SENDER"})
        st = res_s.get_json()["token"]
        res_p = self.client.post("/api/auth/signup", json={"phone": "9122223333", "name": "P", "password": "p", "role": "PARTNER"})
        pt = res_p.get_json()["token"]

        order_res = self.client.post("/api/orders", headers={"Authorization": f"Bearer {st}"}, json={
            "receiver_phone": "9988776655", "pickup_address": "A", "delivery_address": "B"
        })
        order_id = order_res.get_json()["order_id"]
        pickup_otp = order_res.get_json()["pickup_otp"]

        self.client.post(f"/api/orders/{order_id}/pay", headers={"Authorization": f"Bearer {st}"})
        self.client.post("/api/delivery/accept", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id})

        # Repeat arrived_pickup
        arr1 = self.client.post("/api/delivery/arrived-pickup", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id})
        arr2 = self.client.post("/api/delivery/arrived-pickup", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id})
        self.assertEqual(arr1.status_code, 200)
        self.assertEqual(arr2.status_code, 200)

        # Repeat verify_pickup
        vp1 = self.client.post("/api/delivery/verify-pickup", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id, "otp": pickup_otp})
        vp2 = self.client.post("/api/delivery/verify-pickup", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id, "otp": pickup_otp})
        self.assertEqual(vp1.status_code, 200)
        self.assertEqual(vp2.status_code, 200)

        arrived_destination = self.client.post("/api/delivery/arrived-destination", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id})
        self.assertEqual(arrived_destination.status_code, 200)

        # Repeat verify_delivery with the sender-only OTP generated for this order.
        delivery_otp = self.client.get(f"/api/orders/{order_id}/otps", headers={"Authorization": f"Bearer {st}"}).get_json()["delivery_otp"]
        vd1 = self.client.post("/api/delivery/verify-delivery", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id, "otp": delivery_otp})
        vd2 = self.client.post("/api/delivery/verify-delivery", headers={"Authorization": f"Bearer {pt}"}, json={"order_id": order_id, "otp": delivery_otp})
        self.assertEqual(vd1.status_code, 200)
        self.assertEqual(vd2.status_code, 200)

        # Verify history count for DELIVERED is 1 (no duplicates)
        histories = list(db["orderhistories"].find({"order_id": order_id, "status": "DELIVERED"}))
        self.assertEqual(len(histories), 1)

    def test_05_concurrent_expiry_processing(self):
        """Test concurrent expiry processing does not duplicate refunds or history events"""
        res_s = self.client.post("/api/auth/signup", json={"phone": "9833334444", "name": "Ex", "password": "p", "role": "SENDER"})
        st = res_s.get_json()["token"]

        order_res = self.client.post("/api/orders", headers={"Authorization": f"Bearer {st}"}, json={
            "receiver_phone": "9988776655", "pickup_address": "A", "delivery_address": "B"
        })
        order_id = order_res.get_json()["order_id"]
        self.client.post(f"/api/orders/{order_id}/pay", headers={"Authorization": f"Bearer {st}"})

        # Set deadline to past
        for doc in db["orders"].documents:
            if str(doc.get("_id")) == order_id:
                doc["acceptance_deadline_at"] = (datetime.utcnow() - timedelta(minutes=10)).isoformat()

        # Run check_and_expire_orders concurrently
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(check_and_expire_orders, db) for _ in range(5)]
            for f in futures:
                f.result()

        # Verify order status is EXPIRED and history has exactly 1 EXPIRED entry
        order = db["orders"].find_one({"_id": __import__('bson').ObjectId(order_id)})
        self.assertEqual(order["status"], "EXPIRED")
        histories = list(db["orderhistories"].find({"order_id": order_id, "status": "EXPIRED"}))
        self.assertEqual(len(histories), 1)

if __name__ == "__main__":
    unittest.main()
