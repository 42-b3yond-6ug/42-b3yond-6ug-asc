#include "utils.h"

/*
 * Project Constants
 */

#if defined(MODE_Fuzz) || defined(MODE_Inprocess) || defined(MODE_Test)
#define PATH_HARNESS "/root/harness"
#define PATH_BLOB "/root/blob"
#ifdef MODE_Inprocess
#define PATH_CORPUS "/mnt/shared/corpus"
#define PATH_OLD_CORPUS "/mnt/shared/old_corpus"
#endif
#endif

#ifdef MODE_Shell
#define PATH_SHELL "/bin/sh"
#endif

#ifdef VIRTME
#define BIN_UDEV "/lib/systemd/systemd-udevd"
#else
#define BIN_MDEV "/bin/mdev"
#define MDEV_SETTLE_TIME_IN_SECONDS 3
#endif

void fail(const char *msg, ...) {
  int e = errno;
  va_list args;
  va_start(args, msg);
  vfprintf(stderr, msg, args);
  va_end(args);
  fprintf(stderr, " (errno %d)\n", e);
  _exit(1);
}

int is_directory_empty(const char *dirname) {
  DIR *dir = opendir(dirname);
  if (dir == NULL) {
    return 1; // Directory does not exist or cannot be opened
  }
  struct dirent *entry;
  int is_empty = 1;
  while ((entry = readdir(dir)) != NULL) {
    if (entry->d_type == DT_REG) {
      is_empty = 0;
      break;
    }
  }
  closedir(dir);
  return is_empty;
}

/*
 * Entrypoint
 */

int main(int argc, char *argv[]) {
  // sanity check
  if (argc != 1) {
    ABORT_WITH("unexpected arguments for %s", argv[0]);
  }
  LOG_INFO("guest agent started");

  // configure environment variables
  if (setenv("PATH", "/bin:/sbin:/usr/bin:/usr/sbin:/usr/local/bin", 1) != 0) {
    ABORT_WITH_ERRNO("unable to configure environment variable");
  }

  // mount filesystems
  checked_mount("proc", "/proc", "proc", MS_NOSUID | MS_NOEXEC | MS_NODEV);
  checked_mount("sys", "/sys", "sysfs", MS_NOSUID | MS_NOEXEC | MS_NODEV);
  checked_mount("tmp", "/tmp", "tmpfs", MS_NOSUID | MS_NOEXEC | MS_NODEV);
  checked_mount("run", "/run", "tmpfs", MS_NOSUID | MS_NOEXEC | MS_NODEV);
  checked_mount("dev", "/dev", "devtmpfs", MS_NOSUID | MS_NOEXEC);
  checked_mount("debug", "/sys/kernel/debug", "debugfs",
                MS_NOSUID | MS_NOEXEC | MS_NODEV);
  checked_mkdir("dev/pts");
  checked_mount("devpts", "/dev/pts", "devpts", MS_NOSUID | MS_NOEXEC);

#ifdef MODE_Inprocess
  checked_mkdir("/mnt/shared");
  checked_mount_with_data("host0", "/mnt/shared", "9p",
                          MS_NOSUID | MS_NOEXEC | MS_NODEV,
                          "trans=virtio,version=9p2000.L");

  if (!checked_exists(PATH_CORPUS)) {
    checked_mkdir(PATH_CORPUS);
  }
#endif

  checked_mount_tmpfs("/dev/shm");
  checked_mount_tmpfs("/var/cache");
  checked_mount_tmpfs("/var/log");
  checked_mount_tmpfs("/var/tmp");
  checked_mkdir("/run/dbus");

  sync();
  LOG_INFO("filesystems mounted");

  // setup devices
#ifdef VIRTME
  // setup udev
  const char *sys_helper = "/sys/kernel/uevent_helper";
  if (checked_exists(sys_helper)) {
    checked_trunc(sys_helper);
  }
  checked_exec(BIN_UDEV, "--daemon", "--resolve-names=never", NULL);
  checked_exec("udevadm", "trigger", "--type=subsystems", "--action=add", NULL);
  checked_exec("udevadm", "trigger", "--type=devices", "--action=add", NULL);
  checked_exec("udevadm", "settle", NULL);
#else
  // setup mdev (an alternative to udev)
  const char *sys_hotplug = "/proc/sys/kernel/hotplug";
  if (checked_exists(sys_hotplug)) {
    checked_write_or_create(sys_hotplug, BIN_MDEV, strlen(BIN_MDEV));
  }
  checked_exec(BIN_MDEV, "-s", NULL);
  sleep(MDEV_SETTLE_TIME_IN_SECONDS);
#endif
  LOG_INFO("devices ready");

  // setup network
  checked_exec("ip", "link", "set", "dev", "lo", "up", NULL);
  LOG_INFO("network ready");

#ifdef VIRTME
  // setup systemd
  checked_exec("systemd-tmpfiles", "--create", "--boot",
               "--exclude-prefix=/dev", "--exclude-prefix=/root", NULL);
#endif

#ifdef MODE_Test
  // testing mode
  LOG_INFO("entered testing mode");
  checked_exec(PATH_HARNESS, PATH_BLOB, NULL);
#endif

#ifdef MODE_Fuzz
  // fuzzing mode
  LOG_INFO("entered fuzzing mode");
  checked_exec(PATH_HARNESS, PATH_BLOB, NULL);
#endif

#ifdef MODE_Inprocess
  LOG_INFO("entered in-process mode");

  // merge corpus
  if (!checked_exists(PATH_OLD_CORPUS)) {
    checked_mkdir(PATH_OLD_CORPUS);
  }
  if (!is_directory_empty(PATH_CORPUS)) {
    checked_exec("/bin/sh", "-c",
                 "cp -r " PATH_CORPUS "/* " PATH_OLD_CORPUS "/", NULL);
    checked_exec("/bin/sh", "-c", "rm -rf " PATH_CORPUS "/*", NULL);
  }
  checked_exec(PATH_HARNESS, PATH_CORPUS, PATH_OLD_CORPUS, "-set_cover_merge=1",
               "-timeout=10", "-ignore_timeouts=1", NULL);
  // execute
  checked_exec("/bin/sh", "-c",
               "while true; do " PATH_HARNESS
               " -close_fd_mask=1 -timeout=10 -ignore_timeouts=1 "
               "-save_minimized_corpus=1 " PATH_CORPUS "; done",
               NULL);
#endif

#ifdef MODE_Shell
  // shell mode
  LOG_INFO("entered shell mode");
  checked_exec(PATH_SHELL, NULL);
#endif

  reboot(RB_POWER_OFF);
  return 0;
}
