"""Shared Azure Blob Storage helpers used by offline work workers."""

from __future__ import annotations

import io
from collections.abc import Iterator
from contextlib import contextmanager

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient


@contextmanager
def create_blob_service(
	connection_string: str | None,
	account_url: str | None,
) -> Iterator[BlobServiceClient]:
	"""Create and close a Blob client using a connection string or identity."""
	credential: DefaultAzureCredential | None = None
	if connection_string:
		service = BlobServiceClient.from_connection_string(connection_string)
	else:
		if not account_url:
			raise ValueError("Defina AZURE_STORAGE_CONNECTION_STRING ou AZURE_STORAGE_ACCOUNT_URL.")
		credential = DefaultAzureCredential()
		service = BlobServiceClient(account_url=account_url, credential=credential)
	try:
		yield service
	finally:
		service.close()
		if credential is not None:
			credential.close()


def download_blob_bytes(client: BlobServiceClient, container: str, name: str) -> io.BytesIO:
	"""Download a blob into memory without writing a temporary file."""
	blob = client.get_blob_client(container=container, blob=name)
	return io.BytesIO(blob.download_blob().readall())
