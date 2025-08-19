# kernel_bisect

Find the bug introducing commit

## Building

`docker build . -t crs-kernel-bisect`

## Sample Usage

1. prepare the CP
```sh
    cd challenge-001-linux-cp
    make cpsrc-prepare
    make docker-pull
```

2. run biset for POV
python3 locator.py challenge-001-linux-cp cp_name filename harness_name
example:
```sh
    python3 locator.py challenge-001-linux-cp linux_kernel challenge-001-linux-cp/exemplar_only/blobs/sample_solve.bin linux_test_harness
```


