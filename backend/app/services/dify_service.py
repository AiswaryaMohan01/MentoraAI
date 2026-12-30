import json
import logging
import os
from typing import Dict

import httpx

logger = logging.getLogger(__name__)

DIFY_BASE_URL = os.getenv("DIFY_BASE_URL", "http://localhost/v1")
DIFY_API_KEY = os.getenv("DIFY_API_KEY", "")

HEADERS = {
    "Authorization": f"Bearer {DIFY_API_KEY}",
    "Content-Type": "application/json",
}

INDEXING_CONFIG = json.dumps(
    {
        "indexing_technique": "high_quality",
        "process_rule": {
            "mode": "custom",
            "rules": {
                "pre_processing_rules": [
                    {"id": "remove_extra_spaces", "enabled": True},
                    {"id": "remove_urls_emails", "enabled": False},
                ],
                "segmentation": {"separator": "\n\n", "max_tokens": 1200, "chunk_overlap": 200},
            },
        },
    }
)


async def create_knowledge_base(course_name: str) -> str:
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{DIFY_BASE_URL}/datasets",
            headers=HEADERS,
            json={
                "name": course_name,
                "indexing_technique": "high_quality",
                "permission": "only_me",
            },
        )
        if response.status_code >= 400:
            raise Exception(
                f"Failed to create Dify knowledge base for '{course_name}': "
                f"{response.status_code} {response.text}"
            )
        data = response.json()
        dataset_id = data.get("id")
        if not dataset_id:
            raise Exception(f"Dify knowledge base created without dataset id for '{course_name}'")
        return dataset_id


async def upload_document(dataset_id: str, file_path: str, file_name: str) -> Dict:
    async with httpx.AsyncClient(timeout=120) as client:
        with open(file_path, "rb") as f:
            response = await client.post(
                f"{DIFY_BASE_URL}/datasets/{dataset_id}/document/create_by_file",
                headers={"Authorization": f"Bearer {DIFY_API_KEY}"},
                files={"file": (file_name, f, "application/pdf")},
                data={"data": INDEXING_CONFIG},
            )
        if response.status_code >= 400:
            raise Exception(
                f"Failed to upload document '{file_name}' to Dify dataset '{dataset_id}': "
                f"{response.status_code} {response.text}"
            )
        return response.json()


async def delete_knowledge_base(dataset_id: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.delete(f"{DIFY_BASE_URL}/datasets/{dataset_id}", headers=HEADERS)
            if response.status_code == 404:
                logger.warning(f"[DIFY] Dataset not found: {dataset_id}")
                return
            if response.status_code >= 400:
                logger.warning(
                    f"[DIFY] Failed deleting dataset {dataset_id}: "
                    f"{response.status_code} {response.text}"
                )
    except Exception as e:
        logger.warning(f"[DIFY] Failed deleting dataset {dataset_id}: {e}")


async def delete_document(dataset_id: str, document_id: str) -> None:
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.delete(
                f"{DIFY_BASE_URL}/datasets/{dataset_id}/documents/{document_id}",
                headers=HEADERS,
            )
            if response.status_code == 404:
                logger.warning(f"[DIFY] Document not found: {document_id}")
                return
            if response.status_code >= 400:
                logger.warning(
                    f"[DIFY] Failed deleting document {document_id} from dataset {dataset_id}: "
                    f"{response.status_code} {response.text}"
                )
    except Exception as e:
        logger.warning(f"[DIFY] Failed deleting document {document_id} from dataset {dataset_id}: {e}")
