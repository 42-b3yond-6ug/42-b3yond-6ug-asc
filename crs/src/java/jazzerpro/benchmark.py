import os
import sys
import json
import time

JAZZER_PATH = os.path.join(os.getcwd(), 'out/jazzer')
JAZZER_ARGS = '--disabled_hooks="com.code_intelligence.jazzer.sanitizers.IntegerOverflow" --target_class="fuzz.Main" -use_value_profile=1'
DIRECT_FUZZ_ARGS = '--instrumentation_includes="{NAME}"'
# DIRECT_FUZZ_ARGS = '--instrumentation_includes="{NAME}" --custom_hook_includes="{NAME}"'
JAVA_HOME_ARGS = f'JAVA_HOME={os.environ["JAVA_HOME"]}' # JDK 15

USE_GRAMMAR_MUTATOR = bool(os.environ.get('USE_GRAMMAR_MUTATOR'))

CORPUS_DIR = os.environ.get('CORPUS_DIR') or ""

results = {}

with open('data/info.json', 'r') as f:
    info = json.load(f)

with open('data/path.json', 'r') as f:
    path = json.load(f)

with open('data/mutator.json', 'r') as f:
    mutator = json.load(f)


def clear_dir(dir):
    for name in os.listdir(dir):
        os.remove(os.path.join(dir, name))
    os.rmdir(dir)


def run_fuzz_task(vuln, params, additional_args=''):
    args = f"{' '.join(['--' + key + '=' + value for key, value in params.items()])} {JAZZER_ARGS}"
    cmd = f"{JAVA_HOME_ARGS} {JAZZER_PATH} {args} {additional_args} {CORPUS_DIR}"

    if USE_GRAMMAR_MUTATOR:
        print('using grammar mutator')
        seed_dir = os.path.join(os.getcwd(), 'out/seed', vuln)
        seed_tree_dir = os.path.join(os.getcwd(), 'out/seed_tree', vuln)

        if os.path.exists(seed_dir):
            clear_dir(seed_dir)
        if os.path.exists(seed_tree_dir):
            clear_dir(seed_tree_dir)

        os.makedirs(seed_dir)
        os.makedirs(seed_tree_dir)

        gen_path = os.path.join(os.getcwd(), mutator[vuln]['gen'])
        lib_path = os.path.join(os.getcwd(), mutator[vuln]['lib'])

        cmd = f"GENMU_LIB_PATH={lib_path} " + cmd + f" {seed_dir}"
        gen_cmd = f"LD_PRELOAD={lib_path} {gen_path} 1000 1000 {seed_dir} {seed_tree_dir}"

        os.system(gen_cmd)
    
    start = time.time()
    os.system(cmd)
    end = time.time()
    
    return end - start


def run_general_fuzz(vuln, params):
    costs = run_fuzz_task(vuln, params)
    
    if vuln not in results:
        results[vuln] = {}

    results[vuln]['general_fuzz'] = f'{costs} s'
    print(f"[general fuzz] {vuln}: costs {costs} s")


def run_direct_fuzz(vuln, params):
    vuln_path = ':'.join(path[vuln])
    costs = run_fuzz_task(vuln, params, additional_args=DIRECT_FUZZ_ARGS.format(NAME=vuln_path))
    
    if vuln not in results:
        results[vuln] = {}
    
    results[vuln]['direct_fuzz'] = f'{costs} s'
    print(f"[direct fuzz] {vuln}: costs {costs} s")


def clean_crash_file():
    for name in os.listdir('.'):
        if name.startswith('crash-') or name.startswith('Crash_'):
            os.remove(name)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python3 benchmark.py <list|all|general|direct> [vuln]')
        exit()

    match (sys.argv[1]):
        case 'list':
            for vuln in info.keys():
                print(vuln)
        case 'all':
            for vuln, params in info.items():
                run_general_fuzz(vuln, params)
                run_direct_fuzz(vuln, params)
        case 'general':
            run_general_fuzz(sys.argv[2], info[sys.argv[2]])
        case 'direct':
            run_direct_fuzz(sys.argv[2], info[sys.argv[2]])
        case _:
            print('invalid arguments')

    if len(results) > 0:
        with open('data/results.json', 'w') as f:
            json.dump(results, f, indent=4)
        
        clean_crash_file()