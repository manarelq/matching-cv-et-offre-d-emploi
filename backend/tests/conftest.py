import os
import tempfile

# Doit être défini AVANT l'import de l'application (lecture de la config au chargement).
_tmp = tempfile.mkdtemp()
os.environ.update(
    DATABASE_URL=f"sqlite:///{_tmp}/test.db",
    UPLOAD_DIR=f"{_tmp}/uploads",
    LLM_PROVIDER="mock",
    SECRET_KEY="test-secret",
    ADMIN_EMAIL="admin@test.local",
    ADMIN_PASSWORD="Admin12345!",
    SMTP_HOST="",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app
    from app.services import seed

    with TestClient(app) as c:
        seed.main()  # 2 offres + 5 candidatures fictives « en attente »
        yield c
