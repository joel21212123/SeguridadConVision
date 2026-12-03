"""Run only for end-to-end tests; actual backend always uses Supabase."""
import os
from pathlib import Path
import uvicorn
from scv6.main import create_app
from tests.support.local import LocalRepository
uvicorn.run(create_app(LocalRepository(Path(os.environ["SCV6_TEST_DATA_DIR"])),"test"),host="127.0.0.1",port=8086,access_log=False)
