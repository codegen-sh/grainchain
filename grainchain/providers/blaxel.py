"""Blaxel provider implementation for Grainchain."""

from datetime import datetime
import time
import uuid

from grainchain.core.config import ProviderConfig
from grainchain.core.exceptions import AuthenticationError, ProviderError
from grainchain.core.interfaces import (
    ExecutionResult,
    FileInfo,
    SandboxConfig,
    SandboxStatus,
)
from grainchain.providers.base import BaseSandboxProvider, BaseSandboxSession

try:
    from blaxel.core import SandboxInstance
    from blaxel.core.sandbox.types import SandboxLifecycle
    from blaxel.core.client.models import ExpirationPolicy

    BLAXEL_AVAILABLE = True
except ImportError:
    BLAXEL_AVAILABLE = False

class BlaxelProvider(BaseSandboxProvider):
    """Blaxel sandbox provider implementation."""

    def __init__(self, config: ProviderConfig):
        """Initialize Blaxel provider."""
        if not BLAXEL_AVAILABLE:
            raise ImportError(
                "Blaxel provider requires the 'blaxel' package. "
                "Install it with: pip install grainchain[blaxel]"
            )

        super().__init__(config)

        # Get configuration values
        self.api_key = self.get_config_value("api_key")
        self.workspace = self.get_config_value("workspace")
        self.image = self.get_config_value("image", "blaxel/prod-base:latest")
        self.region = self.get_config_value("region", "us-pdx-1")
        self.memory = self.get_config_value("memory", 4096)  # Memory in MB
        self.ttl = self.get_config_value("ttl", None)  # TTL in format "1h", "10m", "30s", etc.
        self.expires = self.get_config_value("expires", None)  # Expires date in format "2025-10-07T14:53:46.300398334Z"
        self.ttl_idle = self.get_config_value("ttl_idle", None)  # TTL idle in format "30m", "1h", "10m", "30s", etc. For deleting after inactivity.
        
        # Set up authentication if provided
        if self.api_key and self.workspace:
            import os
            os.environ["BL_API_KEY"] = self.api_key
            os.environ["BL_WORKSPACE"] = self.workspace

    @property
    def name(self) -> str:
        """Provider name."""
        return "blaxel"

    async def _create_session(self, config: SandboxConfig) -> "BlaxelSandboxSession":
        """Create a new Blaxel sandbox session."""
        try:
            # Generate a unique name for the sandbox
            sandbox_name = f"grainchain-{uuid.uuid4().hex[:8]}"
            
            # Get configuration with fallbacks
            name = config.provider_config.get("name", sandbox_name)
            image = config.image or self.image
            memory = int(config.provider_config.get("memory", self.memory))
            region = config.provider_config.get("region", self.region)
            ports = config.provider_config.get("ports", [])
            ttl = config.provider_config.get("ttl", self.ttl)
            expires = config.provider_config.get("expires", self.expires)
            ttl_idle = config.provider_config.get("ttl_idle", self.ttl_idle)
            
            # Create Blaxel sandbox
            blaxel_sandbox = await self._create_blaxel_sandbox(
                name=name,
                image=image,
                memory=memory,
                region=region,
                ports=ports,
                ttl=ttl,
                expires=expires,
                ttl_idle=ttl_idle,
            )

            session = BlaxelSandboxSession(
                sandbox_id=name,
                provider=self,
                config=config,
                blaxel_sandbox=blaxel_sandbox,
            )

            return session

        except Exception as e:
            raise ProviderError(
                f"Blaxel sandbox creation failed: {e}", self.name, e
            ) from e

    async def _create_blaxel_sandbox(
        self, name: str, image: str, memory: int, region: str, ports: list, ttl: int | None, expires: str | None, ttl_idle: str | None
    ) -> "SandboxInstance":
        """Create a Blaxel sandbox instance."""
        lifecycle = None
        if ttl_idle:
            lifecycle = SandboxLifecycle(expiration_policies=[ExpirationPolicy(type_="ttl-idle", value=ttl_idle, action="delete")])
        return await SandboxInstance.create({
            "name": name,
            "image": image,
            "memory": memory,
            "region": region,
            "ports": ports,
            "ttl": ttl,
            "expires": expires,
            "lifecycle": lifecycle,
        })    
        
        

class BlaxelSandboxSession(BaseSandboxSession):
    """Blaxel sandbox session implementation."""

    def __init__(
        self,
        sandbox_id: str,
        provider: BlaxelProvider,
        config: SandboxConfig,
        blaxel_sandbox: "SandboxInstance",
    ):
        """Initialize Blaxel session."""
        super().__init__(sandbox_id, provider, config)
        self.blaxel_sandbox = blaxel_sandbox
        self._set_status(SandboxStatus.RUNNING)

    async def execute(
        self,
        command: str,
        timeout: int | None = None,
        working_dir: str | None = None,
        environment: dict[str, str] | None = None,
    ) -> ExecutionResult:
        """Execute a command in the Blaxel sandbox."""
        
        start_time = time.time()
        
        try:
            # Execute in thread pool
            process = await self.blaxel_sandbox.process.exec({
                "command": command,
                "workingDir": working_dir,
                "env": environment,
            })

            await self.blaxel_sandbox.process.wait(process.pid, max_wait=(timeout or self._config.timeout) * 1000, interval=250)
            execution_time = time.time() - start_time

            process = await self.blaxel_sandbox.process.get(process.pid)

            return ExecutionResult(
                stdout=process.logs,
                stderr=process.logs,
                return_code=process.exit_code,
                execution_time=execution_time,
                success=process.exit_code == 0,
                command=command,
            )

        except Exception as e:
            execution_time = time.time() - start_time
            
            # Handle timeout errors
            if "timeout" in str(e).lower():
                return ExecutionResult(
                    stdout="",
                    stderr=f"Command timed out after {timeout or self._config.timeout} seconds",
                    return_code=-1,
                    execution_time=execution_time,
                    success=False,
                    command=command,
                )
            else:
                return ExecutionResult(
                    stdout="",
                    stderr=str(e),
                    return_code=-1,
                    execution_time=execution_time,
                    success=False,
                    command=command,
                )

    async def upload_file(
        self, path: str, content: str | bytes, mode: str = "w"
    ) -> None:
        """Upload a file to the Blaxel sandbox."""
        
        try:
            if mode == "w":
                await self.blaxel_sandbox.fs.write(path, content)
            else:
                await self.blaxel_sandbox.fs.write_binary(path, content)
            
        except Exception as e:
            raise ProviderError(
                f"File upload failed: {e}", self._provider.name, e
            ) from e

    async def download_file(self, path: str) -> str:
        """Download a file from the Blaxel sandbox."""
        try:
            content = await self.blaxel_sandbox.fs.read(path)
            return content
            
        except Exception as e:
            raise ProviderError(
                f"File download failed: {e}", self._provider.name, e
            ) from e

    async def list_files(self, path: str = ".") -> list[FileInfo]:
        """List files in the Blaxel sandbox."""
        try:
            files = await self.blaxel_sandbox.fs.ls(path)
            
            file_infos = []
            for file in files.files:
                # Extract file information from the Blaxel file object
                # Handle ISO format with fractional seconds (e.g., '2025-10-07T14:53:46.300398334Z')
                timestamp_str = file.last_modified.rstrip('Z')  # Remove the 'Z' suffix
                if '.' in timestamp_str:
                    # Handle fractional seconds by trimming to microseconds (6 digits max)
                    base, frac = timestamp_str.rsplit('.', 1)
                    frac = frac[:6].ljust(6, '0')  # Pad or trim to 6 digits
                    timestamp_str = f"{base}.{frac}"
                last_modified = datetime.fromisoformat(timestamp_str)
                modified_time = last_modified.timestamp()
                file_infos.append(
                    FileInfo(
                        name=file.name,
                        path=f"{path}/{file.name}",
                        size=file.size,
                        is_directory=False,
                        modified_time=modified_time
                    )
                )
        
            for directory in files.subdirectories:
                # Subdirectories might be strings or objects
                file_infos.append(
                    FileInfo(
                        name=directory.name,
                        path=f"{path}/{directory.name}",
                        size=0,  # Directories don't have size
                        is_directory=True,
                        modified_time=None,  # May not have modification time
                    )
                )
            return file_infos

        except Exception as e:
            raise ProviderError(
                f"Failed to list files: {e}", self._provider.name, e
            ) from e

    async def create_snapshot(self) -> str:
        """Create a snapshot of the current Blaxel sandbox state."""
        raise NotImplementedError("Snapshots are automatically managed by the Blaxel Platform, no manual snapshot creation is needed. See https://docs.blaxel.ai/Sandboxes/Overview for more information.")

    async def restore_snapshot(self, snapshot_id: str) -> None:
        """Restore Blaxel sandbox to a previous snapshot."""
        raise NotImplementedError("Snapshots are automatically managed by the Blaxel Platform, no manual snapshot restoration is needed. See https://docs.blaxel.ai/Sandboxes/Overview for more information.")

    async def _cleanup(self) -> None:
        """Clean up Blaxel sandbox resources."""
        try:
            # Try different methods to clean up the sandbox
            await SandboxInstance.delete(self.blaxel_sandbox.metadata.name)
        except Exception as e:
            # Log but don't raise - cleanup should be best effort
            import logging
            logging.getLogger(__name__).warning(f"Error deleting Blaxel sandbox: {e}")

    async def close(self) -> None:
        """Delete the Blaxel sandbox session."""
        if not self._closed:
            try:
                await self._cleanup()
            finally:
                self._closed = True
                self._set_status(SandboxStatus.STOPPED)
