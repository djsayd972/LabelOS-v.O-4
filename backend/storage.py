"""Private tenant-aware object storage adapters."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
import os
import socket
import uuid

from app_config import is_production_like


class StorageConfigurationError(RuntimeError): pass
class MalwareDetectedError(RuntimeError): pass
class ScanUnavailableError(RuntimeError): pass


class PrivateStorage(ABC):
    @abstractmethod
    async def put(self, tenant_id: str, content: bytes, suffix: str = "") -> str: ...
    @abstractmethod
    async def get(self, tenant_id: str, key: str) -> bytes: ...
    @abstractmethod
    async def delete(self, tenant_id: str, key: str) -> None: ...

    @staticmethod
    def assert_tenant_key(tenant_id: str, key: str) -> None:
        if not key.startswith(f"{tenant_id}/") or ".." in Path(key).parts:
            raise PermissionError("object does not belong to tenant")


class LocalPrivateStorage(PrivateStorage):
    """Development-only private filesystem adapter."""
    def __init__(self, root: str):
        if is_production_like():
            raise StorageConfigurationError("local storage is forbidden in production")
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def _path(self, tenant_id, key):
        self.assert_tenant_key(tenant_id, key)
        path = (self.root / key).resolve()
        if self.root not in path.parents:
            raise PermissionError("invalid object path")
        return path

    async def put(self, tenant_id, content, suffix=""):
        key = f"{tenant_id}/{uuid.uuid4().hex}{suffix}"
        path = self._path(tenant_id, key); path.parent.mkdir(parents=True, exist_ok=True, mode=0o700); path.write_bytes(content); os.chmod(path, 0o600)
        return key
    async def get(self, tenant_id, key): return self._path(tenant_id, key).read_bytes()
    async def delete(self, tenant_id, key): self._path(tenant_id, key).unlink(missing_ok=True)


class S3PrivateStorage(PrivateStorage):
    """Private S3-compatible adapter; objects are never assigned public ACLs."""
    def __init__(self, *, bucket, client, prefix="labelos"):
        if not bucket: raise StorageConfigurationError("STORAGE_BUCKET is required")
        self.bucket, self.client, self.prefix = bucket, client, prefix.strip("/")
    def _provider_key(self, key): return f"{self.prefix}/{key}"
    async def put(self, tenant_id, content, suffix=""):
        key = f"{tenant_id}/{uuid.uuid4().hex}{suffix}"
        self.client.put_object(Bucket=self.bucket, Key=self._provider_key(key), Body=content, ServerSideEncryption="AES256", ContentType="application/octet-stream")
        return key
    async def get(self, tenant_id, key):
        self.assert_tenant_key(tenant_id, key)
        return self.client.get_object(Bucket=self.bucket, Key=self._provider_key(key))["Body"].read()
    async def delete(self, tenant_id, key):
        self.assert_tenant_key(tenant_id, key); self.client.delete_object(Bucket=self.bucket, Key=self._provider_key(key))


@dataclass(frozen=True)
class ScanResult:
    clean: bool
    scanner: str


class MalwareScanner(ABC):
    @abstractmethod
    async def scan(self, content: bytes) -> ScanResult: ...


class ClamAVScanner(MalwareScanner):
    """ClamAV INSTREAM adapter; unavailable/malformed responses fail closed."""
    def __init__(self, host: str, port: int = 3310, timeout: float = 10): self.host, self.port, self.timeout = host, port, timeout
    async def scan(self, content: bytes) -> ScanResult:
        if not self.host: raise ScanUnavailableError("CLAMAV_HOST is required")
        try:
            with socket.create_connection((self.host, self.port), self.timeout) as conn:
                conn.sendall(b"zINSTREAM\0")
                for offset in range(0, len(content), 65536):
                    chunk = content[offset:offset+65536]; conn.sendall(len(chunk).to_bytes(4, "big") + chunk)
                conn.sendall((0).to_bytes(4, "big")); response = conn.recv(4096).decode(errors="replace")
        except OSError as exc: raise ScanUnavailableError("malware scanner unavailable") from exc
        if response.endswith("OK\0") or response.rstrip("\0\n").endswith("OK"): return ScanResult(True, "clamav")
        if "FOUND" in response: raise MalwareDetectedError("malware detected")
        raise ScanUnavailableError("malware scanner returned an invalid response")


class DeterministicTestScanner(MalwareScanner):
    async def scan(self, content: bytes) -> ScanResult:
        if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in content: raise MalwareDetectedError("test malware detected")
        return ScanResult(True, "deterministic-test-scanner")
