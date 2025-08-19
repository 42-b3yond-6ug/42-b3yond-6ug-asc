#![no_main]

use std::os::unix::net::UnixStream;
use std::path::PathBuf;
use std::{env, fs};

use libfuzzer_sys::{fuzz_crossover, fuzz_mutator, fuzz_target};
use log::{info, warn, LevelFilter};
use qce_agent_host::qemu::{QemuProxy, VMExitMode};
use qce_agent_host::utils::{inotify_watch_for_addition, Ivshmem, Vmio};
use rand::Rng;

static mut INITED: bool = false;

const VM_MONITOR_SOCKET: &str = "monitor";
const VM_IVSHMEM_FILE: &str = "ivshmem";
const VM_IVSHMEM_SIZE: usize = 16 * 1024 * 1024;

static mut VMIO: Option<&mut Vmio> = None;
static mut QEMU: Option<QemuProxy> = None;
static mut IVSHMEM: Option<Ivshmem> = None;

extern "C" {
    pub fn SubmitLibfuzzerCoverage(pc: u64);
}
extern "C" {
    pub fn ProtoFuzzerInputOne(
        data: *const u8,
        size: usize,
        out: *mut u8,
        max_out_size: usize,
    ) -> usize;
}
extern "C" {
    pub fn ProtoFuzzerCustomMutator(
        data: *mut u8,
        size: usize,
        max_size: usize,
        seed: u32,
    ) -> usize;
}
extern "C" {
    pub fn ProtoFuzzerCustomCrossover(
        data1: *const u8,
        size1: usize,
        data2: *const u8,
        size2: usize,
        out: *mut u8,
        max_out_size: usize,
        seed: u32,
    ) -> usize;
}

fuzz_target!(|data: &[u8]| {
    unsafe {
        let work_dir = env::var("AIXCC_KERNEL_FUZZ_WORK_DIR")
            .map(PathBuf::from)
            .unwrap_or_else(|_| panic!("AIXCC_KERNEL_FUZZ_WORK_DIR not set"));
        let path_crash = work_dir.join("crashes");

        if !INITED {
            // get arguments
            let verbose = env::var("AIXCC_KERNEL_FUZZ_VERBOSE").is_ok();
            let comm_dir = env::var("AIXCC_KERNEL_FUZZ_COMM_DIR")
                .map(PathBuf::from)
                .unwrap_or_else(|_| panic!("AIXCC_KERNEL_FUZZ_COMM_DIR not set"));

            // setup logging
            env_logger::builder()
                .format_timestamp(None)
                .format_target(false)
                .format_module_path(false)
                .filter_level(if verbose {
                    LevelFilter::Debug
                } else {
                    LevelFilter::Warn
                })
                .init();

            // create work directories
            fs::create_dir_all(&work_dir)
                .unwrap_or_else(|e| panic!("error creating work directory: {}", e));
            if !path_crash.exists() {
                fs::create_dir_all(&path_crash)
                    .unwrap_or_else(|e| panic!("error creating crash directory: {}", e));
            }

            // wait for ivshmem to be created
            inotify_watch_for_addition(&comm_dir, VM_IVSHMEM_FILE)
                .unwrap_or_else(|e| panic!("error waiting for creation of ivshmem: {}", e));
            info!("QEMU is up and running");

            let path_ivshmem = comm_dir.join(VM_IVSHMEM_FILE);
            IVSHMEM = Some(
                Ivshmem::new(&path_ivshmem, VM_IVSHMEM_SIZE)
                    .unwrap_or_else(|e| panic!("error mapping ivshmem: {}", e)),
            );
            let ivshmem = IVSHMEM.as_mut().unwrap();

            VMIO = Some(ivshmem.vmio());
            let vmio = VMIO.as_deref_mut().unwrap();
            vmio.init()
                .unwrap_or_else(|e| panic!("error initializing vmio: {}", e));
            info!("vmio initialized");

            // connect to QEMU monitor
            let path_monitor_socket = comm_dir.join(VM_MONITOR_SOCKET);
            let stream = Box::new(
                UnixStream::connect(path_monitor_socket)
                    .unwrap_or_else(|e| panic!("error connecting to QEMU monitor socket: {}", e)),
            );
            QEMU = Some(
                QemuProxy::new(Box::leak(stream))
                    .unwrap_or_else(|e| panic!("error negotiating with the QEMU-QMP: {}", e)),
            );
            info!("QEMU-QMP connected");
            let qemu = QEMU.as_mut().unwrap();

            // sync with guest on start-up
            vmio.wait_on_host();
            info!("guest agent is ready");

            // save a live snapshot
            qemu.snapshot_save()
                .unwrap_or_else(|e| panic!("error taking a snapshot: {}", e));
            info!("live snapshot is taken");

            // done with initialization
            INITED = true;
        }

        let vmio = VMIO.as_deref_mut().unwrap();
        let qemu = QEMU.as_mut().unwrap();

        // invoke data feeder
        let mut out = vec![0u8; 1048576];
        let out_size = ProtoFuzzerInputOne(data.as_ptr(), data.len(), out.as_mut_ptr(), out.len());
        if out_size == 0 {
            return;
        }
        out.truncate(out_size);

        // send data to guest, which also release the guest
        vmio.send_fuzz_input(&out, out_size);
        info!("notified guest agent to continue");

        // TODO: use FFI to convert proto data -> raw data
        // NOTE(mengxu): is this done or needed ???

        // wait for guest to stop
        match qemu
            .wait_for_guest_reset(vmio, 30)
            .unwrap_or_else(|e| panic!("error waiting for status events from VM: {}", e))
        {
            VMExitMode::Loop => {
                // retrieve kcov from vm and submit kcov to libfuzzer
                info!("stop normally, getting kcov info from vm");
                let kcov_info = vmio.get_kcov_info();
                for cov in kcov_info {
                    SubmitLibfuzzerCoverage(cov);
                }
            }
            VMExitMode::Host => {
                // this is unexpected
                panic!("guest vm stopped by host");
            }
            VMExitMode::Hard | VMExitMode::Soft => {
                info!("guest vm attempting to shutdown or reboot");

                // save fuzz input
                let path_crash_file = path_crash.join(format!(
                    "crash-{}",
                    Rng::gen_range(&mut rand::thread_rng(), 0..1000000000)
                ));
                fs::write(&path_crash_file, &out)
                    .unwrap_or_else(|e| panic!("error writing crash file: {}", e));
                panic!(
                    "Found a crash, input saved to {}",
                    path_crash_file.to_string_lossy()
                );
            }
            VMExitMode::TLE => {
                warn!("guest vm does not stop after timeout");
                // do nothing, let snapshot be reloaded
            }
        };

        // always refresh from a new snapshot
        qemu.snapshot_load()
            .unwrap_or_else(|e| panic!("error restoring a snapshot: {}", e));
        info!("snapshot reloaded");
    }
});

fuzz_mutator!(
    |data: &mut [u8], size: usize, max_size: usize, _seed: u32| {
        // TODO: use FFI to call libprotobuf-mutator
        // NOTE(mengxu): is this done or needed ???
        unsafe {
            return ProtoFuzzerCustomMutator(data.as_mut_ptr(), size, max_size, _seed);
        }
    }
);

fuzz_crossover!(|data1: &[u8], data2: &[u8], out: &mut [u8], seed: u32| {
    unsafe {
        return ProtoFuzzerCustomCrossover(
            data1.as_ptr(),
            data1.len(),
            data2.as_ptr(),
            data2.len(),
            out.as_mut_ptr(),
            out.len(),
            seed,
        );
    }
});
