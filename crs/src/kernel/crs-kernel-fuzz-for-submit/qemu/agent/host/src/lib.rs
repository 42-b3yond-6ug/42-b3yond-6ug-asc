use std::os::unix::net::UnixStream;
use std::path::PathBuf;

use log::{error, info, LevelFilter};
use structopt::StructOpt;

use crate::qemu::{QemuProxy, VMExitMode};
use crate::utils::{inotify_watch_for_addition, Ivshmem};

pub mod config;
pub mod qemu;
pub mod utils;

const VM_MONITOR_SOCKET: &str = "monitor";
const VM_IVSHMEM_FILE: &str = "ivshmem";
const VM_IVSHMEM_SIZE: usize = 16 * 1024 * 1024;

#[derive(StructOpt)]
struct Options {
    /// path to the temporary workspace directory
    path_tmp: PathBuf,
    /// whether we want verbose information
    #[structopt(short, long)]
    verbose: bool,
}

pub fn entrypoint() {
    let args = Options::from_args();
    env_logger::builder()
        .format_timestamp(None)
        .format_target(false)
        .format_module_path(false)
        .filter_level(if args.verbose {
            LevelFilter::Debug
        } else {
            LevelFilter::Info
        })
        .init();

    // wait for ivshmem to be created
    info!("ivshmem file will create on {}", args.path_tmp.display());
    inotify_watch_for_addition(&args.path_tmp, VM_IVSHMEM_FILE)
        .unwrap_or_else(|e| panic!("error waiting for creation of ivshmem: {}", e));
    info!("QEMU is up and running");

    let path_ivshmem = args.path_tmp.join(VM_IVSHMEM_FILE);
    let mut ivshmem = Ivshmem::new(&path_ivshmem, VM_IVSHMEM_SIZE)
        .unwrap_or_else(|e| panic!("error mapping ivshmem: {}", e));

    let vmio = ivshmem.vmio();
    vmio.init()
        .unwrap_or_else(|e| panic!("error initializing vmio: {}", e));
    info!("vmio initialized");

    // connect to QEMU monitor
    let path_monitor_socket = args.path_tmp.join(VM_MONITOR_SOCKET);
    let stream = UnixStream::connect(path_monitor_socket)
        .unwrap_or_else(|e| panic!("error connecting to QEMU monitor socket: {}", e));
    let mut qemu = QemuProxy::new(&stream)
        .unwrap_or_else(|e| panic!("error negotiating with the QEMU-QMP: {}", e));
    info!("QEMU-QMP connected");

    // create inter-process communication file with Python AI agent
    let path_ipc = args.path_tmp.join("ipc");
    // create file with size 16M
    std::fs::OpenOptions::new()
        .write(true)
        .create(true)
        .open(&path_ipc)
        .unwrap_or_else(|e| panic!("error creating ipc file: {}", e))
        .set_len(VM_IVSHMEM_SIZE as u64)
        .unwrap_or_else(|e| panic!("error setting size of ipc file: {}", e));
    info!("ipc file is created at {}", path_ipc.display());
    let mut ipc = Ivshmem::new(&path_ipc, VM_IVSHMEM_SIZE)
        .unwrap_or_else(|e| panic!("error mapping ipc: {}", e));
    info!("ipc is mapped");
    let io_ipc = ipc.vmio();
    info!("io_ipc is initialized");
    io_ipc
        .init()
        .unwrap_or_else(|e| panic!("error initializing ipc: {}", e));

    info!("io_ipc is ready");
    // sync with guest on start-up
    vmio.wait_on_host();
    info!("guest agent is ready");

    // save a live snapshot
    qemu.snapshot_save()
        .unwrap_or_else(|e| panic!("error taking a snapshot: {}", e));
    info!("live snapshot is taken");

    // fuzzing loop
    loop {
        // get the input data from python ai agent
        info!("waiting for ai agent to send data");
        io_ipc.wait_on_host();
        let data = io_ipc.recv_data(); // data is a Vec<u8>

        // release the guest
        // vmio.post_to_guest();
        // send fuzz input
        vmio.send_fuzz_input(&data, data.len());
        info!("notified guest agent to continue");

        // wait for guest to stop
        // TODO: sync-up with the logic in the `fuzz` directory
        match qemu
            .wait_for_guest_reset(vmio, 30)
            .unwrap_or_else(|e| panic!("error waiting for status events from VM: {}", e))
        {
            VMExitMode::Loop => (),
            VMExitMode::Soft | VMExitMode::Hard | VMExitMode::Host => break,
            VMExitMode::TLE => info!("timeout waiting for guest to stop"),
        }
        info!("guest vm stopped");

        // get kcov data
        let kcov_data = vmio.get_kcov_info();
        // send kcov data to python ai agent
        io_ipc.send_kcov_info(&kcov_data);
        info!("kcov data sent to ai agent");

        // always refresh from a new snapshot
        qemu.snapshot_load()
            .unwrap_or_else(|e| panic!("error restoring a snapshot: {}", e));
        info!("snapshot reloaded");
    }

    // technically we should never reach here
    error!("guest vm is forced to exit in an unexpected way");

    // drop the ivshmem at the end
    drop(ivshmem);
}
