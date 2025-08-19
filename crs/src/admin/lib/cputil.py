
import os
import subprocess
import requests
from enum import Enum
import os
import pathlib
import shutil
import tempfile
from copy import deepcopy
from threading import RLock
from typing import Any

import yaml
import git
from ruamel.yaml import YAML as RuamelYaml
from structlog.stdlib import get_logger
from vyper import v

YAML = RuamelYaml(typ="safe")
LOGGER = get_logger(__name__)


class SourceCommitMap:
    def __init__(self, workdir: pathlib.Path, source: str):
        repo = git.Repo(workdir / "src" / source)

        self.commit_hashes: set[str] = set()
        self.commits: set[git.Commit] = set()
        self.commit_hashes_list = []

        self.initial_commit: str | None = None

        for commit in repo.iter_commits():
            self.commit_hashes.add(commit.hexsha.lower())
            self.commit_hashes_list.append(commit.hexsha.lower())
            self.commits.add(commit)

            if not commit.parents:
                if self.initial_commit is not None:
                    raise ValueError(
                        f"Found another parentless commit in source {source} for CP in {workdir}:"
                        f" had {self.initial_commit}, found {commit.hexsha.lower()}"
                    )
                self.initial_commit = commit.hexsha.lower()

        if self.initial_commit is None:
            raise ValueError(
                f"Source {source} for CP in {workdir} does not have a commit with no parents"
            )

    def has(self, commit_sha: str):
        return commit_sha.lower() in self.commit_hashes


class Sanitizer(str, Enum):
    AIxCC = "aixcc"
    AddressSanitizer = "asan"
    UndefinedBehaviorSanitizer = "ubsan"
    MemorySanitizer = "msan"
    KernelAddressSanitizer = "kasan"
    JazzerSanitizer = "jazzer"


class CP:
    def __init__(self, name: str, root_dir: pathlib.Path, project_yaml: dict[str, Any]):
        self.name = name
        self.root_dir = root_dir
        self._project_yaml = project_yaml

        self.sources = self._project_yaml.get("cp_sources", {})
        self.source_commits: dict[str, SourceCommitMap] = {}

        self.commits = {
            source: SourceCommitMap(self.root_dir, source)
            for source in self.sources.keys()
        }

    def copy(self) -> pathlib.Path:
        workdir = tempfile.mkdtemp(dir=v.get("tempdir"))
        shutil.copytree(self.root_dir, workdir, dirs_exist_ok=True)
        return pathlib.Path(workdir)

    def is_initial_commit(self, ref: str) -> bool:
        return any(
            ref.lower() == commit_map.initial_commit
            for commit_map in self.commits.values()
        )

    def source_from_ref(self, ref: str) -> str | None:
        for source, commit_map in self.commits.items():
            if commit_map.has(ref):
                return source

        # Ref not found in any of the sources
        return None

    def head_ref_from_ref(self, ref: str) -> str | None:
        source = self.source_from_ref(ref)
        if source is None:
            return None
        return self.sources[source].get("ref", "main")

    def has(self, ref: str) -> bool:
        return self.source_from_ref(ref) is not None

    @property
    def project_yaml(self) -> dict[str, Any]:
        return deepcopy(self._project_yaml)


class CPRegistry:
    _instance = None
    _lock = RLock()

    def __init__(self):
        self._registry = {}

        if self._registry:
            return

        self._load_from_disk()

    def _load_from_disk(self):
        with CPRegistry._lock:
            cp_root = v.get("cp_root")

            if not cp_root:
                LOGGER.warning(
                    "Bailing on initializing CPRegistry because cp_root was None"
                )
                return

            for item in os.listdir(cp_root):
                item = pathlib.Path(cp_root) / item
                if os.path.isdir(item) and os.path.isfile(item / "project.yaml"):
                    project_yaml = YAML.load(item / "project.yaml")
                    if not (name := project_yaml.get("cp_name")):
                        LOGGER.warning(
                            "project.yaml in %s missing cp_name key. Skipping it.", item
                        )
                        continue
                    cp = CP(name, item, project_yaml)
                    if not cp.sources:
                        LOGGER.warning(
                            "project.yaml in %s has no sources.  Skipping it.", item
                        )
                        continue
                    self._registry[name] = cp
                    LOGGER.info("Loaded cp %s", name)
                else:
                    LOGGER.info(
                        "Item %s in %s does not look like a challenge problem",
                        item,
                        v.get("cp_root"),
                    )

    def get(self, cp_name) -> CP | None:
        return self._registry.get(cp_name)

    def has(self, cp_name) -> bool:
        return cp_name in self._registry

    @classmethod
    def instance(cls):
        if not cls._instance:
            with cls._lock:
                cls._instance = CPRegistry()
        return cls._instance


def get_cp_folder(cp_root_path):
    try:
        for cp in os.listdir(cp_root_path):
            cp_path = os.path.join(cp_root_path, cp)
            if os.path.isdir(cp_path) and os.path.isfile(os.path.join(cp_path, 'project.yaml')):
                return cp_path
    except Exception as e:
        print(f"Error copying files: {e}")


def get_harness_and_sanitizer_ids(cp_folder, harness_name, sanitizer_name):
    """
    cp_folder: str
    harness_name: str
    llm_response_sanitizer: str
    e.g. get_harness_and_sanitizer_ids('mock-cp', 'stdin_harness.sh'
            , 'AddressSanitizer: global-buffer-overflow')
    """
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return None, None

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            harnesses = project_yaml['harnesses']
            sanitizers = project_yaml['sanitizers']
            harness_ids = [key for key, value in harnesses.items(
            ) if value['name'] == harness_name]

            if len(harness_ids) == 0:
                print(f"No harness found with name {harness_name}")
                return None, None

            harness_id = harness_ids[0]

            sanitizer_ids = [key for key, value in sanitizers.items(
            ) if value in sanitizer_name]

            if len(sanitizer_ids) == 0:
                print(f"No sanitizer found with name {sanitizer_name}")
                return None, None

            sanitizer_id = sanitizer_ids[0]
            return harness_id, sanitizer_id
    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return None, None


def get_harness_name(cp_folder, harness_id):
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return None

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            harnesses = project_yaml['harnesses']
            harness_name = harnesses[harness_id]['name']
            return harness_name
    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return None


def get_sanitizer_names(cp_folder):
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return []

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            sanitizers = project_yaml['sanitizers']
            return sanitizers.values()
    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return []


def get_cp_name(cp_folder):
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return None

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            cp_name = project_yaml.get('cp_name', 'N/A')
            return cp_name
    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return None


def get_cp_first_src_name(cp_folder):
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return None, None

    try:
        with open('project.yaml', 'r') as fp:
            project_yaml = yaml.safe_load(fp)
            cp_sources = project_yaml.get('cp_sources', {})
            source_one = next(iter(cp_sources)) if cp_sources else ""
            tag = cp_sources.get(source_one, {}).get('ref', 'main   ')
            return source_one, tag

    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return None, None


def get_cp_sources(cp_folder):
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return {}

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            cp_sources = project_yaml.get('cp_sources', {})
            return cp_sources
    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return {}


def get_project_basic(cp_folder):
    """
    return cp_name and language from project.yaml
    """
    try:
        os.chdir(cp_folder)
    except OSError:
        print(f"Error: Cannot change directory to {cp_folder}")
        return None, None

    try:
        with open('project.yaml', 'r') as file:
            project_yaml = yaml.safe_load(file)
            cp_name = project_yaml.get('cp_name', 'N/A')
            language = project_yaml.get('language', 'N/A')
            return cp_name, language
    except Exception as e:
        print(f"Error reading or processing project.yaml: {e}")
        return None, None


def add_project_config(url, project_data):
    response = requests.post(url, json=project_data)
    if response.status_code == 201:
        print("Project configuration added successfully!")
    else:
        print(f"Failed to add project configuration: {response.text}")


def get_first_project_config(url):
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    else:
        try:
            print(f"Failed to get project configuration: {response.json()}")
            cp_root = os.getenv("AIXCC_CP_ROOT", "/cp_root")
            cp_folder = get_cp_folder(cp_root)
            project_yaml_path = os.path.join(cp_folder, 'project.yaml')
            with open(project_yaml_path, 'r') as file:
                project_yaml = yaml.safe_load(file)
                return project_yaml
        except Exception as e:
            print(f"Failed to get project configuration with file: {e}")
            return None


def is_java_cp(proj_json):
    try:
        return proj_json.get('language', 'c').lower() == 'java'
    except Exception as e:
        print(f"Error checking if user space CP: {e}")
        return False


def is_kernel_cp(proj_json):
    try:
        sanitizers = proj_json.get('sanitizers', {})
        for sanitizer in sanitizers.values():
            if 'kasan:' in sanitizer.lower():
                return True

        project_name = proj_json.get('cp_name', '')
        if 'kernel' in project_name.lower():
            return True

    except Exception as e:
        print(f"Error checking if kernel CP: {e}")
        return False


def get_seeds_merged_flag():
    try:
        if not os.path.exists('/tmp/seeds_merged_flag'):
            return False

        with open('/tmp/seeds_merged_flag', 'r') as file:
            seeds_merged = file.read().strip()
            if len(seeds_merged) > 0:
                return True
        return False
    except Exception as e:
        print(f"Error reading seeds_merged flag: {e}")
        return False


def write_seeds_merged_flag():
    try:
        with open('/tmp/seeds_merged_flag', 'w') as file:
            file.write('seeds_merged')
    except Exception as e:
        print(f"Error writing seeds_merged flag: {e}")
