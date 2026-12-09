import unittest
import json
import secrets
from datetime import datetime, timedelta
from dotenv import load_dotenv
from backend.app import app
from backend.services.db_service import get_db

load_dotenv()

app.config['TESTING'] = True
app.config['RATELIMIT_ENABLED'] = False
db = get_db()

class QuickDropOTPTestCase(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        cls.client = app.test_client()
        
    def setUp(self):
        if db is not None:
            db["users"].delete_many({})
            db["orders"].delete_many({})
            
            sender_phone = "98" + "".join([str(secrets.randbelow(10)) for _ in range(8)])
            partner_phone = "91" + "".join([str(secrets.randbelow(10)) for _ in range(8)])
            
            res = self.client.post("/api/auth/signup", json={
                "phone": sender_phone,
                "name": "Test Sender",
                "password": "password123",
                "role": "SENDER"
            })
            self.sender_token = res.get_json().get("token")
            
            res = self.client.post("/api/auth/signup", json={
                "phone": partner_phone,
                "name": "Test Partner",
                "password": "password123",
                "role": "PARTNER"
            })
            self.partner_token = res.get_json().get("token")

    def _accept_order(self, order_id):
        self.assertEqual(self.client.post(
            f"/api/orders/{order_id}/pay",
            headers={"Authorization": f"Bearer {self.sender_token}"}
        ).status_code, 200)
        self.assertEqual(self.client.post(
            "/api/delivery/accept",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id}
        ).status_code, 200)

    def _prepare_pickup_verification(self, order_id):
        self._accept_order(order_id)
        self.assertEqual(self.client.post(
            "/api/delivery/arrived-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id}
        ).status_code, 200)

    def test_01_order_creation_and_pickup_otp(self):
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertIn("order_id", data)
        self.assertIn("pickup_otp", data)
        self.assertIn("tracking_token", data)

    def test_02_pickup_verification_success(self):
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        data = res.get_json()
        order_id = data["order_id"]
        pickup_otp = data["pickup_otp"]
        self._prepare_pickup_verification(order_id)

        verify_res = self.client.post("/api/delivery/verify-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={
                "order_id": order_id,
                "otp": pickup_otp
            }
        )
        self.assertEqual(verify_res.status_code, 200)
        verify_data = verify_res.get_json()
        self.assertEqual(verify_data["status"], "PICKED_UP")

    def test_03_invalid_pickup_otp_rejected(self):
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        data = res.get_json()
        order_id = data["order_id"]
        self._prepare_pickup_verification(order_id)

        verify_res = self.client.post("/api/delivery/verify-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={
                "order_id": order_id,
                "otp": "000000"
            }
        )
        self.assertEqual(verify_res.status_code, 400)

    def test_04_delivery_cannot_complete_before_pickup(self):
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        data = res.get_json()
        order_id = data["order_id"]
        self._accept_order(order_id)

        delivery_res = self.client.post("/api/delivery/verify-delivery",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={
                "order_id": order_id,
                "otp": "654321"
            }
        )
        self.assertEqual(delivery_res.status_code, 400)

    def test_05_sender_delivery_otp_is_visible_only_after_destination_arrival(self):
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        data = res.get_json()
        order_id = data["order_id"]
        pickup_otp = data["pickup_otp"]
        tracking_token = data["tracking_token"]
        self._prepare_pickup_verification(order_id)

        public_track_res = self.client.get(f"/api/track/{tracking_token}")
        self.assertEqual(public_track_res.status_code, 200)
        self.assertNotIn("delivery_otp", public_track_res.get_json())

        self.client.post("/api/delivery/verify-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id, "otp": pickup_otp}
        )

        sender_otps_before_arrival = self.client.get(
            f"/api/orders/{order_id}/otps",
            headers={"Authorization": f"Bearer {self.sender_token}"}
        )
        self.assertEqual(sender_otps_before_arrival.status_code, 200)
        self.assertIsNone(sender_otps_before_arrival.get_json().get("delivery_otp"))

        arrival_res = self.client.post(
            "/api/delivery/arrived-destination",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id}
        )
        self.assertEqual(arrival_res.status_code, 200)
        self.assertEqual(arrival_res.get_json()["status"], "ARRIVED_AT_DESTINATION")

        sender_otps_after_arrival = self.client.get(
            f"/api/orders/{order_id}/otps",
            headers={"Authorization": f"Bearer {self.sender_token}"}
        )
        self.assertEqual(sender_otps_after_arrival.status_code, 200)
        delivery_otp = sender_otps_after_arrival.get_json().get("delivery_otp")
        self.assertTrue(delivery_otp and len(delivery_otp) == 6)

        # Polling the sender-only endpoint must reveal the same order-bound OTP,
        # never mint a replacement code.
        sender_otps_refresh = self.client.get(
            f"/api/orders/{order_id}/otps",
            headers={"Authorization": f"Bearer {self.sender_token}"}
        )
        self.assertEqual(sender_otps_refresh.get_json().get("delivery_otp"), delivery_otp)

        partner_otps = self.client.get(
            f"/api/orders/{order_id}/otps",
            headers={"Authorization": f"Bearer {self.partner_token}"}
        )
        self.assertEqual(partner_otps.status_code, 403)

        public_track_after_arrival = self.client.get(f"/api/track/{tracking_token}")
        self.assertNotIn("delivery_otp", public_track_after_arrival.get_json())

        self.assertEqual(self.client.post(
            "/api/delivery/verify-delivery",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id, "otp": delivery_otp}
        ).status_code, 200)
        sender_otps_after_delivery = self.client.get(
            f"/api/orders/{order_id}/otps",
            headers={"Authorization": f"Bearer {self.sender_token}"}
        )
        self.assertIsNone(sender_otps_after_delivery.get_json().get("delivery_otp"))

    def test_06_expired_otp_rejected(self):
        """Test expired OTP is rejected"""
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        data = res.get_json()
        order_id = data["order_id"]
        pickup_otp = data["pickup_otp"]
        self._prepare_pickup_verification(order_id)

        for doc in db["orders"].documents:
            if str(doc.get("_id")) == order_id:
                doc["pickup_otp_expiry"] = datetime.utcnow() - timedelta(minutes=5)

        verify_res = self.client.post("/api/delivery/verify-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id, "otp": pickup_otp}
        )
        self.assertEqual(verify_res.status_code, 400)

    def test_07_duplicate_pickup_verification_idempotent(self):
        """Test verifying pickup twice is idempotent and succeeds"""
        res = self.client.post("/api/orders", 
            headers={"Authorization": f"Bearer {self.sender_token}"},
            json={
                "receiver_phone": "9988776655",
                "pickup_address": "123 Main St",
                "delivery_address": "456 Market St",
                "item_description": "Documents"
            }
        )
        data = res.get_json()
        order_id = data["order_id"]
        pickup_otp = data["pickup_otp"]
        self._prepare_pickup_verification(order_id)

        self.client.post("/api/delivery/verify-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id, "otp": pickup_otp}
        )

        verify_res_2 = self.client.post("/api/delivery/verify-pickup",
            headers={"Authorization": f"Bearer {self.partner_token}"},
            json={"order_id": order_id, "otp": pickup_otp}
        )
        self.assertEqual(verify_res_2.status_code, 200)

if __name__ == "__main__":
    unittest.main()
