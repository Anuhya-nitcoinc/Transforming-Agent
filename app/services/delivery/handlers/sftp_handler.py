from __future__ import annotations

from app.services.delivery.handlers.folder_handler import DeliveryResult


class SFTPHandler:
    async def deliver(self, file_path: str, destination: str, options: dict | None = None) -> DeliveryResult:
        import paramiko

        options = options or {}
        transport = None
        sftp = None
        try:
            transport = paramiko.Transport((options["host"], int(options.get("port", 22))))
            transport.connect(username=options["username"], password=options.get("password"))
            sftp = paramiko.SFTPClient.from_transport(transport)
            for part in [p for p in destination.strip("/").split("/") if p]:
                current = "/" + part if "current" not in locals() else current + "/" + part
                try:
                    sftp.stat(current)
                except OSError:
                    sftp.mkdir(current)
            remote_path = destination.rstrip("/") + "/" + file_path.split("\\")[-1].split("/")[-1]
            sftp.put(file_path, remote_path)
            sftp.stat(remote_path)
            return DeliveryResult(True, remote_path, None)
        except Exception as exc:
            return DeliveryResult(False, destination, str(exc))
        finally:
            if sftp:
                sftp.close()
            if transport:
                transport.close()
