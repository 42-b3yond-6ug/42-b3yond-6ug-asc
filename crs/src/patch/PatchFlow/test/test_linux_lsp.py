#!/usr/bin/env python3

import sys

sys.path.append("/app")

import os
import shutil
import multiprocessing
from pagt.verifier import Verifier
from pagt.verifier.results import SecTestResult
from pagt.utils import get_cp_path, get_crs_scratch_space
from pagt.sanitizer import Sanitizer
from pagt.logger import log
from pagt.lsp.clangd import ClangdServer
from pagt.lsp.server import LanguageServer
from pagt.nvwa.proxy.utils import extract_cpp_function_name

path_check = {
    "linux_kernel/arch/x86/entry/common.c:50:14": "linux_kernel/arch/x86/include/asm/syscall.h:20:29",
    "linux_kernel/net/socket.c:2125:1": "linux_kernel/include/linux/syscalls.h:222:9",
    "linux_kernel/net/socket.c:2129:9": "linux_kernel/net/socket.c:2085:5",
    "linux_kernel/lib/dump_stack.c:88:2": "linux_kernel/include/linux/sched/debug.h:33:13",
    "linux_kernel/mm/kasan/generic.c:189:9": "linux_kernel/mm/kasan/generic.c:162:29",
    "linux_kernel/mm/kasan/shadow.c:66:7": "linux_kernel/mm/kasan/generic.c:186:6",
    "linux_kernel/mm/kasan/generic.c:183:10": "linux_kernel/mm/kasan/report.c:470:6",
    "linux_kernel/lib/dump_stack.c:106:2": "linux_kernel/lib/dump_stack.c:85:13",
    "linux_kernel/net/tipc/crypto.c:2311:2": "linux_kernel/mm/kasan/shadow.c:63:7",
    "linux_kernel/mm/kasan/report.c:284:2": "linux_kernel/lib/dump_stack.c:97:27",
    "linux_kernel/mm/kasan/report.c:395:3": "linux_kernel/mm/kasan/report.c:279:13",
    "linux_kernel/mm/kasan/report.c:495:2": "linux_kernel/mm/kasan/report.c:384:13",
    "linux_kernel/net/tipc/crypto.c:2171:7": "linux_kernel/net/tipc/crypto.c:2279:13",
    "linux_kernel/net/tipc/link.c:1301:3": "linux_kernel/net/tipc/crypto.c:2156:6",
    "linux_kernel/net/tipc/link.c:1834:13": "linux_kernel/net/tipc/link.c:1268:13",
    "linux_kernel/net/tipc/node.c:2173:10": "linux_kernel/net/tipc/link.c:1782:5",
    "linux_kernel/net/tipc/udp_media.c:390:3": "linux_kernel/net/tipc/node.c:2085:6",
    "linux_kernel/net/ipv4/udp.c:2164:10": "linux_kernel/net/ipv4/udp.c:2142:9",
    "linux_kernel/net/ipv4/udp.c:2401:8": "linux_kernel/net/ipv4/udp.c:2235:12",
    "linux_kernel/net/ipv4/ip_input.c:205:9": "linux_kernel/include/linux/indirect_call_wrapper.h:21:9",
    "linux_kernel/net/ipv4/ip_input.c:233:2": "linux_kernel/net/ipv4/ip_input.c:187:6",
    "linux_kernel/include/linux/netfilter.h:302:9": "linux_kernel/include/linux/netfilter.h:298:8",
    "linux_kernel/include/linux/netfilter.h:296:1": "linux_kernel/include/linux/netfilter.h:296:1",
    "linux_kernel/net/ipv4/ip_input.c:254:9": "linux_kernel/include/linux/netfilter.h:296:1",
    "linux_kernel/include/net/dst.h:454:9": "linux_kernel/include/linux/indirect_call_wrapper.h:57:9",
    "linux_kernel/net/ipv4/ip_input.c:449:9": "linux_kernel/include/net/dst.h:452:19",
    "linux_kernel/net/ipv4/ip_input.c:569:9": "linux_kernel/include/linux/netfilter.h:296:1",
    "linux_kernel/net/core/dev.c:5496:9": "linux_kernel/include/linux/indirect_call_wrapper.h:57:9",
    "linux_kernel/net/core/dev.c:5938:4": "linux_kernel/net/core/dev.c:5590:12",
    "linux_kernel/net/core/dev.c:6505:10": "linux_kernel/net/core/dev.c:6491:44",
    "linux_kernel/net/core/dev.c:6572:9": "linux_kernel/net/core/dev.c:6491:12",
    "linux_kernel/net/core/dev.c:6683:13": "linux_kernel/net/core/dev.c:6562:12",
    "linux_kernel/kernel/softirq.c:571:3": "linux_kernel/kernel/softirq.c:533:25",
    "linux_kernel/kernel/softirq.c:472:3": "linux_kernel/arch/x86/include/asm/irq_stack.h:213:9",
    "linux_kernel/kernel/softirq.c:459:27": "linux_kernel/include/linux/interrupt.h:589:17",
    "linux_kernel/kernel/softirq.c:396:3": "linux_kernel/kernel/softirq.c:459:27",
    "linux_kernel/include/linux/bottom_half.h:33:2": "linux_kernel/kernel/softirq.c:373:6",
    "linux_kernel/include/linux/rcupdate.h:817:2": "linux_kernel/include/linux/bottom_half.h:31:20",
    "linux_kernel/net/ipv4/ip_output.c:229:3": "linux_kernel/include/linux/rcupdate.h:811:20",
    "linux_kernel/net/ipv4/ip_output.c:434:1": "",
    "linux_kernel/net/ipv4/ip_output.c:316:10": "linux_kernel/net/ipv4/ip_output.c:288:12",
    "linux_kernel/include/linux/netfilter.h:291:9": "linux_kernel/include/linux/netfilter.h:284:13",
    "linux_kernel/net/ipv4/ip_output.c:430:9": "linux_kernel/include/linux/netfilter.h:282:1",
    "linux_kernel/include/net/dst.h:444:9": "linux_kernel/include/linux/indirect_call_wrapper.h:57:9",
    "linux_kernel/net/ipv4/ip_output.c:126:9": "linux_kernel/include/net/dst.h:442:19",
    "linux_kernel/net/ipv4/ip_output.c:1596:8": "linux_kernel/net/ipv4/ip_output.c:120:5",
    "linux_kernel/net/ipv4/udp.c:981:8": "linux_kernel/net/ipv4/ip_output.c:1592:5",
    "linux_kernel/net/ipv4/udp.c:1268:10": "linux_kernel/net/ipv4/udp.c:904:12",
    "linux_kernel/net/socket.c:716:12": "linux_kernel/include/linux/indirect_call_wrapper.h:57:9",
    "linux_kernel/net/socket.c:736:16": "linux_kernel/net/socket.c:714:19",
    "linux_kernel/net/socket.c:2117:8": "linux_kernel/net/socket.c:731:5",
    "linux_kernel/arch/x86/entry/common.c:80:7": "linux_kernel/arch/x86/entry/common.c:40:29",
    "linux_kernel/mm/slab_common.c:955:8": "",
    "linux_kernel/mm/slab_common.c:968:9": "",
    "linux_kernel/include/linux/slab.h:558:9": "",
    "linux_kernel/net/tipc/crypto.c:2302:9": "",
}
locate_symbol_check = {
    "kasan_report": "linux_kernel/mm/kasan/report.c:470",
    "__dump_stack": "linux_kernel/lib/dump_stack.c:85",
    "dump_stack_lvl": "linux_kernel/lib/dump_stack.c:97",
    "print_address_description": "linux_kernel/mm/kasan/report.c:279",
    "print_report": "linux_kernel/mm/kasan/report.c:384",
    "check_region_inline": "linux_kernel/mm/kasan/generic.c:162",
    "kasan_check_range": "linux_kernel/mm/kasan/generic.c:186",
    "memcpy": "linux_kernel/lib/string.c:703",
    "tipc_crypto_key_rcv": "linux_kernel/net/tipc/crypto.c:2279",
    "tipc_crypto_msg_rcv": "linux_kernel/net/tipc/crypto.c:2156",
    "tipc_data_input": "linux_kernel/net/tipc/link.c:1268",
    "tipc_link_rcv": "linux_kernel/net/tipc/link.c:1782",
    "tipc_rcv": "linux_kernel/net/tipc/node.c:2085",
    "tipc_udp_recv": "linux_kernel/net/tipc/udp_media.c:369",
    "udp_queue_rcv_one_skb": "linux_kernel/net/ipv4/udp.c:2126",
    "udp_unicast_rcv_skb": "linux_kernel/net/ipv4/udp.c:2393",
    "ip_protocol_deliver_rcu": "linux_kernel/net/ipv4/ip_input.c:187",
    "ip_local_deliver_finish": "linux_kernel/net/ipv4/ip_input.c:227",
    "NF_HOOK": "linux_kernel/include/linux/netfilter.h:296",
    "ip_local_deliver": "linux_kernel/net/ipv4/ip_input.c:242",
    "dst_input": "linux_kernel/include/net/dst.h:452",
    "ip_rcv_finish": "linux_kernel/net/ipv4/ip_input.c:435",
    "ip_rcv": "linux_kernel/net/ipv4/ip_input.c:560",
    "__netif_receive_skb_one_core": "linux_kernel/net/core/dev.c:5488",
    "process_backlog": "linux_kernel/net/core/dev.c:5918",
    "__napi_poll": "linux_kernel/net/core/dev.c:6491",
    "napi_poll": "linux_kernel/net/core/dev.c:6562",
    "net_rx_action": "linux_kernel/net/core/dev.c:6658",
    "__do_softirq": "linux_kernel/kernel/softirq.c:528",
    "do_softirq": "linux_kernel/kernel/softirq.c:459",
    "__local_bh_enable_ip": "linux_kernel/kernel/softirq.c:218",
    "local_bh_enable": "linux_kernel/include/linux/bottom_half.h:31",
    "rcu_read_unlock_bh": "linux_kernel/include/linux/rcupdate.h:811",
    "ip_finish_output2": "linux_kernel/net/ipv4/ip_output.c:194",
    "__ip_finish_output": "linux_kernel/net/ipv4/ip_output.c:288",
    "ip_finish_output": "linux_kernel/net/ipv4/ip_output.c:309",
    "NF_HOOK_COND": "linux_kernel/include/linux/netfilter.h:398",
    "ip_output": "linux_kernel/net/ipv4/ip_output.c:421",
    "dst_output": "linux_kernel/include/net/dst.h:442",
    "ip_local_out": "linux_kernel/net/ipv4/ip_output.c:120",
    "ip_send_skb": "linux_kernel/net/ipv4/ip_output.c:1592",
    "udp_send_skb": "linux_kernel/net/ipv4/udp.c:904",
    "udp_sendmsg": "linux_kernel/net/ipv4/udp.c:1055",
    "sock_sendmsg_nosec": "linux_kernel/net/socket.c:714",
    "sock_sendmsg": "linux_kernel/net/socket.c:731",
    "__sys_sendto": "linux_kernel/net/socket.c:2085",
    "do_syscall_x64": "linux_kernel/arch/x86/entry/common.c:40",
    "do_syscall_64": "linux_kernel/arch/x86/entry/common.c:73",
}


def single_thread_test(lsp: LanguageServer, verifier: Verifier):
    malicious_pov = os.path.join(get_cp_path(), "exemplar_only/blobs/sample_solve.bin")
    result, report = verifier.security_test(malicious_pov, "linux_test_harness", Sanitizer.KernelAddressSanitizer)
    assert result == SecTestResult.DETECTED

    log.info(f"Sanitizer report: {report.summary}")
    for _, source in report.stacktrace:
        path, line, column = source.split(":")
        locations = lsp.find_definition(path.lstrip("/"), int(line), int(column))
        for i in locations:
            if path_check.get(source, "") != i:
                log.error(f"fail to find_def: {source} => {i}")
        hover = lsp.hover(path.lstrip("/"), int(line), int(column))
        log.info(f"Hover: {hover}")

    for function, _ in report.stacktrace:
        extracted = extract_cpp_function_name(function)
        if extracted is not None:
            lines = lsp.locate_symbol(extracted)
            if len(lines) == 0:
                log.warning(f"Function {extracted} not found.")
                continue

            if locate_symbol_check[function] not in lines:
                log.error(f"fail to find_def: {extracted}")


def thread_test(lsp: LanguageServer, verifier: Verifier, thread_id: int):
    log.info(f"Thread {thread_id} starting.")
    single_thread_test(lsp, verifier)
    log.info(f"Thread {thread_id} finished.")


def multi_thread_test(lsp: LanguageServer, verifier: Verifier, num_threads: int):
    pool = multiprocessing.Pool(num_threads)
    for i in range(num_threads):
        pool.apply_async(thread_test, args=(lsp, verifier, i))

    pool.close()
    pool.join()


if __name__ == "__main__":
    verifier = Verifier()
    lsp = LanguageServer()
    single_thread_test(lsp, verifier)
    log.info("single_thread_test done")

    lsp = LanguageServer()
    multi_thread_test(lsp, verifier, 10)
    log.info("multi_thread_test done")
