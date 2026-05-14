"""
Firebase Admin SDK initialisation.
Requires backend/serviceAccountKey.json — download from:
  Firebase Console → Project Settings → Service Accounts → Generate new private key
"""
from pathlib import Path

FIREBASE_AVAILABLE = False
_db = None
_bucket = None

SERVICE_ACCOUNT = Path(__file__).parent / "serviceAccountKey.json"
STORAGE_BUCKET = "bankops-3327b.firebasestorage.app"

try:
    import firebase_admin
    from firebase_admin import credentials, firestore, storage as fb_storage

    if not firebase_admin._apps:
        if SERVICE_ACCOUNT.exists():
            cred = credentials.Certificate(str(SERVICE_ACCOUNT))
            firebase_admin.initialize_app(cred, {"storageBucket": STORAGE_BUCKET})
        else:
            print("[firebase] serviceAccountKey.json not found — syncing to Firestore disabled")
            print("[firebase] See: Firebase Console → Project Settings → Service Accounts")
            raise FileNotFoundError("No service account key")

    _db = firestore.client()
    _bucket = fb_storage.bucket()
    FIREBASE_AVAILABLE = True
    print("[firebase] Connected to Firestore OK")

except FileNotFoundError:
    pass
except Exception as e:
    print(f"[firebase] Init error: {e}")


def get_db():
    return _db if FIREBASE_AVAILABLE else None


def get_bucket():
    return _bucket if FIREBASE_AVAILABLE else None


def batch_write(collection: str, docs: list[dict], id_field: str = "id"):
    """Write a list of dicts to a Firestore collection (upsert by id_field)."""
    if not FIREBASE_AVAILABLE or not _db:
        return
    BATCH_SIZE = 400
    for i in range(0, len(docs), BATCH_SIZE):
        batch = _db.batch()
        for doc in docs[i : i + BATCH_SIZE]:
            doc_id = str(doc.get(id_field, ""))
            ref = _db.collection(collection).document(doc_id)
            batch.set(ref, doc)
        batch.commit()


def set_doc(collection: str, doc_id: str, data: dict):
    """Upsert a single document."""
    if not FIREBASE_AVAILABLE or not _db:
        return
    _db.collection(collection).document(doc_id).set(data)


def upload_report(local_path: str, report_id: str) -> str | None:
    """Upload an Excel file to Firebase Storage, return public URL."""
    if not FIREBASE_AVAILABLE or not _bucket:
        return None
    blob = _bucket.blob(f"reports/{report_id}.xlsx")
    blob.upload_from_filename(local_path, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    blob.make_public()
    return blob.public_url
