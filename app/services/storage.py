import os
from supabase import create_client, Client
from app.config import settings
import logging

logger = logging.getLogger(__name__)

def get_supabase_client() -> Client | None:
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        return None
    try:
        return create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
    except Exception as e:
        logger.error(f"Failed to initialize Supabase client: {e}")
        return None

def upload_to_supabase(local_file_path: str, destination_path: str, bucket_name: str = "uploads") -> str | None:
    """
    Uploads a local file to a Supabase Storage bucket and returns the public URL.
    Returns None if the upload fails or Supabase is not configured.
    """
    client = get_supabase_client()
    if not client:
        return None

    try:
        with open(local_file_path, 'rb') as f:
            res = client.storage.from_(bucket_name).upload(
                file=f,
                path=destination_path,
                file_options={"content-type": "image/jpeg" if destination_path.lower().endswith(".jpg") or destination_path.lower().endswith(".jpeg") else "image/png" if destination_path.lower().endswith(".png") else "application/octet-stream"}
            )
        
        # Get public URL
        public_url = client.storage.from_(bucket_name).get_public_url(destination_path)
        return public_url
    except Exception as e:
        logger.error(f"Supabase upload failed: {e}")
        return None

def download_from_supabase(public_url: str, local_destination_path: str) -> bool:
    """
    Downloads a public file from Supabase and saves it locally.
    Returns True if successful, False otherwise.
    """
    import requests
    try:
        response = requests.get(public_url)
        response.raise_for_status()
        with open(local_destination_path, 'wb') as f:
            f.write(response.content)
        return True
    except Exception as e:
        logger.error(f"Supabase download failed: {e}")
        return False

def delete_from_supabase(public_url: str, bucket_name: str = "uploads") -> bool:
    """
    Deletes a file from Supabase Storage based on its public URL.
    Returns True if successful.
    """
    if not public_url.startswith("http"):
        return False
        
    client = get_supabase_client()
    if not client:
        return False

    try:
        # Extract the filename from the public URL
        # e.g., https://[project].supabase.co/storage/v1/object/public/uploads/filename.jpg
        filename = public_url.split('/')[-1]
        
        # Remove any query parameters
        filename = filename.split('?')[0]
        
        res = client.storage.from_(bucket_name).remove([filename])
        return True
    except Exception as e:
        logger.error(f"Supabase delete failed: {e}")
        return False
