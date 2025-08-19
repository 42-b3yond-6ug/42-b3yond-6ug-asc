#!/opt/venv/bin/python -u

import os
import time
import traceback
import multiprocessing

from pagt.db import Database
from pagt.lsp import LanguageServer
from pagt.nvwa import NvWa
from pagt.verifier import Verifier
from pagt.context import ContextManager
from pagt.utils import get_n_proc
from pagt.logger import log


def worker(id: int, verifier: Verifier, nvwa: NvWa, database: Database):
    log.info(f"Worker {id} is started.")
    try:
        while True:
            database.upstream_sync(verifier)
            result = database.select_pov()
            if result is None:
                time.sleep(10)
                continue

            pagt_pov, ctx_data = result
            log.info(f"Worker {id} is processing PoV {pagt_pov.id}...")
            ctx_mgr = ContextManager(pagt_pov, ctx_data)
            nvwa.repair(ctx_mgr)

            log.info(f"Worker {id} is updating PoV {pagt_pov.id}...")
            database.update_pov(pagt_pov.id, ctx_mgr.get_new_contexts_data(), ctx_mgr.patch_diff is not None)

            if ctx_mgr.patch_diff is None:
                continue
            assert ctx_mgr.patch_source is not None

            database.insert_patch(ctx_mgr.patch_diff, ctx_mgr.patch_source, verifier)
    except Exception as e:
        log.error(f"Worker error: {e}")
        log.error(traceback.format_exc())


if __name__ == "__main__":
    verifier = Verifier()
    language_server = LanguageServer()
    nvwa = NvWa(language_server, verifier)

    ## TODO: put them into environment variables
    db_host = os.getenv("MYDB_HOST").replace("tcp://", "")
    db_user = "user"
    db_pass = "password"
    db_name = "db"
    database_url = f"mysql+pymysql://{db_user}:{db_pass}@{db_host}/{db_name}?charset=utf8mb4"
    database = Database(database_url)

    pool = multiprocessing.Pool(processes=get_n_proc())
    for id in range(get_n_proc()):
        pool.apply_async(worker, args=(id, verifier, nvwa, database))

    pool.close()
    pool.join()
