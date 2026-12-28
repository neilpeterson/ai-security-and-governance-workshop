"""Run state in Azure Blob Storage, so that a hosted agent can draft and a person can approve from their own computer.

Each ticket's folder is copied down before it is read and copied up after it is saved. The agent's
identity never needs an approver's access, and no approval passes through the agent's endpoint.
"""

import shutil
from pathlib import Path

from .service import Run, RunStore


class SharedRunStore(RunStore):
    def __init__(self, folder: Path, container):
        super().__init__(folder)
        self._container = container

    def claim(self, ticket_id: str) -> bool:
        from azure.core.exceptions import ResourceExistsError

        path = self._path(ticket_id)
        try:
            # Storage accepts this for one caller only, whichever host it runs on.
            self._container.upload_blob(f"{ticket_id}/claimed", b"", overwrite=False)
        except ResourceExistsError:
            return False
        shutil.rmtree(path, ignore_errors=True)
        path.mkdir(parents=True, mode=0o700)
        return True

    def save(self, run: Run) -> Run:
        super().save(run)
        folder = self._path(run.ticket_id)
        # run.json goes last: whoever reads it can rely on the checkpoint it names being there.
        for path in sorted((p for p in folder.rglob("*") if p.is_file()), key=lambda p: p.name == "run.json"):
            self._container.upload_blob(f"{run.ticket_id}/{path.relative_to(folder).as_posix()}", path.read_bytes(),
                                        overwrite=True)
        return run

    def load(self, ticket_id: str) -> Run:
        folder = self._path(ticket_id)
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True, mode=0o700)
        for name in list(self._container.list_blob_names(name_starts_with=f"{ticket_id}/")):
            path = (folder / name.removeprefix(f"{ticket_id}/")).resolve()
            if not path.is_relative_to(folder.resolve()):
                raise ValueError(f"unexpected name in the shared state: {name}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self._container.download_blob(name).readall())
        return super().load(ticket_id)

    def all(self) -> list[Run]:
        return [self.load(name.split("/")[0]) for name in sorted(self._container.list_blob_names())
                if name.count("/") == 1 and name.endswith("/run.json")]
