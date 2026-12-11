import os
import sys
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
import certifi
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

db = None
mongo_client = None
_mock_db_singleton = None

class MockCursor(list):
    def sort(self, *args, **kwargs):
        return self

class MockCollection:
    def __init__(self, name=""):
        self.name = name
        self.documents = []

    def _matches_query(self, doc, query):
        if not query:
            return True
        for k, v in query.items():
            if k == "$or":
                sub_match = any(self._matches_query(doc, cond) for cond in v)
                if not sub_match:
                    return False
            else:
                doc_val = doc.get(k)
                if isinstance(v, dict):
                    if "$ne" in v:
                        if str(doc_val) == str(v["$ne"]):
                            return False
                    if "$lte" in v:
                        if doc_val is None or str(doc_val) > str(v["$lte"]):
                            return False
                    if "$gte" in v:
                        if doc_val is None or str(doc_val) < str(v["$gte"]):
                            return False
                    if "$in" in v:
                        if doc_val not in v["$in"] and str(doc_val) not in [str(x) for x in v["$in"]]:
                            return False
                else:
                    if doc_val != v and str(doc_val) != str(v):
                        return False
        return True

    def find_one(self, query):
        for doc in self.documents:
            if self._matches_query(doc, query):
                return doc
        return None

    def find(self, query=None, projection=None):
        results = []
        query = query or {}
        for doc in self.documents:
            if self._matches_query(doc, query):
                results.append(doc)
        return MockCursor(results)

    def insert_one(self, doc):
        # Enforce unique index constraints in MockCollection
        if self.name == "users" and doc.get("phone"):
            for d in self.documents:
                if d.get("phone") == doc.get("phone"):
                    raise DuplicateKeyError(f"Duplicate key error: phone '{doc.get('phone')}' already exists.")
        elif self.name == "orders":
            if doc.get("tracking_token"):
                for d in self.documents:
                    if d.get("tracking_token") == doc.get("tracking_token"):
                        raise DuplicateKeyError(f"Duplicate key error: tracking_token already exists.")
            if doc.get("sender_id") and doc.get("idempotency_key"):
                for d in self.documents:
                    if d.get("sender_id") == doc.get("sender_id") and d.get("idempotency_key") == doc.get("idempotency_key"):
                        raise DuplicateKeyError(f"Duplicate key error: sender_id + idempotency_key already exists.")
        elif self.name == "feedbacks" and doc.get("order_id") and doc.get("user_id"):
            for d in self.documents:
                if d.get("order_id") == doc.get("order_id") and d.get("user_id") == doc.get("user_id"):
                    raise DuplicateKeyError(f"Duplicate key error: feedback already exists for order_id + user_id.")

        if "_id" not in doc:
            from bson import ObjectId
            doc["_id"] = ObjectId()
        else:
            from bson import ObjectId
            if not isinstance(doc["_id"], ObjectId):
                try:
                    doc["_id"] = ObjectId(doc["_id"])
                except Exception:
                    pass
        self.documents.append(doc)
        class Res:
            def __init__(self, inserted_id):
                self.inserted_id = inserted_id
        return Res(doc["_id"])

    def update_one(self, query, update, upsert=False):
        doc = self.find_one(query)
        modified = 0
        if doc:
            if "$set" in update:
                for k, v in update["$set"].items():
                    doc[k] = v
            if "$inc" in update:
                for k, v in update["$inc"].items():
                    doc[k] = doc.get(k, 0) + v
            modified = 1
        elif upsert:
            new_doc = {}
            for k, v in query.items():
                if not isinstance(v, dict):
                    new_doc[k] = v
            if "$set" in update:
                for k, v in update["$set"].items():
                    new_doc[k] = v
            self.documents.append(new_doc)
            modified = 1
        class Res:
            def __init__(self, modified_count):
                self.modified_count = modified_count
        return Res(modified)

    def update_many(self, query, update):
        matched = 0
        for doc in self.documents:
            if self._matches_query(doc, query):
                if "$set" in update:
                    for k, v in update["$set"].items():
                        doc[k] = v
                matched += 1
        class Res:
            def __init__(self, modified_count):
                self.modified_count = modified_count
        return Res(matched)

    def delete_many(self, query):
        if not query:
            count = len(self.documents)
            self.documents.clear()
            return count
        initial_len = len(self.documents)
        self.documents = [doc for doc in self.documents if not self._matches_query(doc, query)]
        return initial_len - len(self.documents)

    def aggregate(self, pipeline):
        return []

    def create_index(self, *args, **kwargs):
        return "index_created"

class MockDatabase(dict):
    def __init__(self):
        super().__init__()
        self.collections = {}

    def __getitem__(self, name):
        if name not in self.collections:
            self.collections[name] = MockCollection(name)
        return self.collections[name]

def init_indexes(db):
    if db is None:
        return
    if type(db).__name__ == "MockDatabase":
        return
    try:
        # 1. users.phone unique
        users_col = db["users"]
        dups = list(users_col.aggregate([
            {"$group": {"_id": "$phone", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}, "_id": {"$ne": None, "$ne": ""}}}
        ]))
        if dups:
            raise ValueError(f"CRITICAL: Existing duplicate phone numbers found in users collection: {dups}. Stopping index creation. Resolve duplicates manually; records were not deleted automatically.")
        users_col.create_index("phone", unique=True)

        # 2. orders.tracking_token unique
        orders_col = db["orders"]
        dup_tokens = list(orders_col.aggregate([
            {"$group": {"_id": "$tracking_token", "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}, "_id": {"$ne": None, "$ne": ""}}}
        ]))
        if dup_tokens:
            raise ValueError(f"CRITICAL: Existing duplicate tracking tokens found in orders collection: {dup_tokens}. Stopping index creation.")
        orders_col.create_index("tracking_token", unique=True)

        # orders.sender_id + idempotency_key unique (partial index only when idempotency_key is present and non-null)
        try:
            orders_col.create_index(
                [("sender_id", 1), ("idempotency_key", 1)],
                unique=True,
                partialFilterExpression={"idempotency_key": {"$exists": True, "$ne": None}}
            )
        except Exception as idx_err:
            print(f"Note on orders idempotency index: {idx_err}")

        # 3. feedbacks.order_id + user_id compound unique
        feedbacks_col = db["feedbacks"]
        dup_feedbacks = list(feedbacks_col.aggregate([
            {"$group": {"_id": {"order_id": "$order_id", "user_id": "$user_id"}, "count": {"$sum": 1}}},
            {"$match": {"count": {"$gt": 1}, "_id.order_id": {"$ne": None}, "_id.user_id": {"$ne": None}}}
        ]))
        if dup_feedbacks:
            raise ValueError(f"CRITICAL: Existing duplicate feedback entries found for (order_id, user_id): {dup_feedbacks}. Stopping index creation.")
        feedbacks_col.create_index([("order_id", 1), ("user_id", 1)], unique=True)
        print("MongoDB unique indexes successfully initialized/verified.")
    except Exception as e:
        print(f"Index initialization warning/error: {type(e).__name__}: {e}")
        raise e

def check_and_expire_orders(db):
    if db is None:
        return
    now_iso = datetime.utcnow().isoformat()
    expired_orders = list(db["orders"].find({"status": "MATCHING", "acceptance_deadline_at": {"$lte": now_iso}}))
    for o in expired_orders:
        oid = str(o["_id"])
        # Atomic update to prevent concurrent duplicate expiration/refund
        res = db["orders"].update_one(
            {"_id": o["_id"], "status": "MATCHING"},
            {"$set": {"status": "EXPIRED", "refund_status": "demo_refunded", "refunded_at": now_iso}}
        )
        if res.modified_count > 0:
            db["payments"].update_one(
                {"order_id": oid},
                {"$set": {"payment_status": "REFUNDED", "refund_status": "demo_refunded", "refunded_at": now_iso}},
                upsert=True
            )
            # Check if EXPIRED history already exists
            existing_hist = db["orderhistories"].find_one({"order_id": oid, "status": "EXPIRED"})
            if not existing_hist:
                db["orderhistories"].insert_one({
                    "order_id": oid,
                    "status": "EXPIRED",
                    "timestamp": now_iso,
                    "created_at": datetime.utcnow()
                })

def init_db(testing=False):
    global db, mongo_client, _mock_db_singleton
    if db is not None and not testing:
        return db

    is_running_tests = 'unittest' in sys.modules or testing or os.environ.get("FLASK_ENV") == "testing"

    if is_running_tests:
        if _mock_db_singleton is None:
            _mock_db_singleton = MockDatabase()
        db = _mock_db_singleton
        return db

    try:
        uri = MONGO_URI.strip() if MONGO_URI else ""
        if not uri:
            raise ValueError("MONGO_URI environment variable is not set.")

        mongo_client = MongoClient(uri, tlsCAFile=certifi.where(), serverSelectionTimeoutMS=5000)
        mongo_client.admin.command('ping')
        db = mongo_client["quick_dropDB"]
        init_indexes(db)
        print("Successfully connected to MongoDB Atlas database: quick_dropDB")
        return db
    except Exception as e:
        print(f"CRITICAL: Failed to connect to MongoDB Atlas production database. Error: {type(e).__name__}")
        raise e

def get_db():
    global db, _mock_db_singleton
    if db is not None:
        return db
    return init_db()
