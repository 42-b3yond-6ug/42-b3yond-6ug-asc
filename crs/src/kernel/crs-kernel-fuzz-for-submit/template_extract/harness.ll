; ModuleID = 'harness/harness.c'
source_filename = "harness/harness.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-pc-linux-gnu"

%struct.sockaddr_in = type { i16, i16, %struct.in_addr, [8 x i8] }
%struct.in_addr = type { i32 }
%struct.sockaddr = type { i16, [14 x i8] }
%struct.sockaddr_nl = type { i16, i16, i32, i32 }
%struct.msghdr = type { i8*, i32, %struct.iovec*, i64, i8*, i64, i32 }
%struct.iovec = type { i8*, i64 }
%struct.nlmsghdr = type { i32, i16, i16, i32, i32 }
%struct.stat = type { i64, i64, i64, i32, i32, i32, i32, i64, i64, i64, i64, %struct.timespec, %struct.timespec, %struct.timespec, [3 x i64] }
%struct.timespec = type { i64, i64 }

@g_sockfd = dso_local local_unnamed_addr global i32 -1, align 4
@.str = private unnamed_addr constant [70 x i8] c"[INFO] Opening socket with Domain: %d Type: %d Protocol: %d Port: %d\0A\00", align 1
@g_sockaddr = dso_local global %struct.sockaddr_in zeroinitializer, align 4
@.str.1 = private unnamed_addr constant [10 x i8] c"127.0.0.1\00", align 1
@.str.2 = private unnamed_addr constant [40 x i8] c"[INFO] Sending data flags: %x size: %x\0A\00", align 1
@.str.3 = private unnamed_addr constant [71 x i8] c"[INFO] Sending netlink type: %x flags: %x prot: %x seq %x pktlen: %lx\0A\00", align 1
@.str.4 = private unnamed_addr constant [7 x i8] c"socket\00", align 1
@.str.5 = private unnamed_addr constant [5 x i8] c"bind\00", align 1
@.str.6 = private unnamed_addr constant [7 x i8] c"sendto\00", align 1
@.str.7 = private unnamed_addr constant [30 x i8] c"[INFO] Executing %d commands\0A\00", align 1
@.str.9 = private unnamed_addr constant [29 x i8] c"[ERROR] Unknown command: %x\0A\00", align 1
@str = private unnamed_addr constant [25 x i8] c"[INFO] Sending completed\00", align 1
@str.14 = private unnamed_addr constant [28 x i8] c"send_netlink_packet() error\00", align 1
@str.15 = private unnamed_addr constant [28 x i8] c"[ERROR] Failed to open file\00", align 1
@str.16 = private unnamed_addr constant [20 x i8] c"Failed to stat file\00", align 1
@str.17 = private unnamed_addr constant [10 x i8] c"Need file\00", align 1

; Function Attrs: nounwind uwtable
define dso_local i32 @setup_socket(i32 noundef %domain, i32 noundef %type, i32 noundef %protocol, i16 noundef zeroext %port) local_unnamed_addr #0 {
entry:
  %conv = zext i16 %port to i32
  %call = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([70 x i8], [70 x i8]* @.str, i64 0, i64 0), i32 noundef %domain, i32 noundef %type, i32 noundef %protocol, i32 noundef %conv)
  %call1 = tail call i32 @socket(i32 noundef %domain, i32 noundef %type, i32 noundef %protocol) #13
  store i32 %call1, i32* @g_sockfd, align 4, !tbaa !5
  %cmp = icmp slt i32 %call1, 0
  br i1 %cmp, label %return.sink.split, label %if.end

if.end:                                           ; preds = %entry
  tail call void @llvm.memset.p0i8.i64(i8* noundef nonnull align 4 dereferenceable(16) bitcast (i32* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2, i32 0) to i8*), i8 0, i64 12, i1 false)
  %conv3 = trunc i32 %domain to i16
  store i16 %conv3, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 0), align 4, !tbaa !9
  %rev.i = tail call i16 @llvm.bswap.i16(i16 %port) #13
  store i16 %rev.i, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 1), align 2, !tbaa !13
  %call5 = tail call i32 @inet_aton(i8* noundef getelementptr inbounds ([10 x i8], [10 x i8]* @.str.1, i64 0, i64 0), %struct.in_addr* noundef getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2)) #13
  %cmp6 = icmp eq i32 %call5, 0
  br i1 %cmp6, label %if.then8, label %return

if.then8:                                         ; preds = %if.end
  %0 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %call9 = tail call i32 @close(i32 noundef %0) #13
  br label %return.sink.split

return.sink.split:                                ; preds = %entry, %if.then8
  store i32 -1, i32* @g_sockfd, align 4, !tbaa !5
  br label %return

return:                                           ; preds = %return.sink.split, %if.end
  %retval.0 = phi i32 [ 0, %if.end ], [ -1, %return.sink.split ]
  ret i32 %retval.0
}

; Function Attrs: nofree nounwind
declare noundef i32 @printf(i8* nocapture noundef readonly, ...) local_unnamed_addr #1

; Function Attrs: nounwind
declare i32 @socket(i32 noundef, i32 noundef, i32 noundef) local_unnamed_addr #2

; Function Attrs: argmemonly mustprogress nofree nounwind willreturn writeonly
declare void @llvm.memset.p0i8.i64(i8* nocapture writeonly, i8, i64, i1 immarg) #3

; Function Attrs: nounwind
declare i32 @inet_aton(i8* noundef, %struct.in_addr* noundef) local_unnamed_addr #2

declare i32 @close(i32 noundef) local_unnamed_addr #4

; Function Attrs: nounwind uwtable
define dso_local i32 @send_data(i8* noundef %buf, i32 noundef %flags, i32 noundef %sz) local_unnamed_addr #0 {
entry:
  %call = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.2, i64 0, i64 0), i32 noundef %flags, i32 noundef %sz)
  %0 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %conv = zext i32 %sz to i64
  %call1 = tail call i64 @sendto(i32 noundef %0, i8* noundef %buf, i64 noundef %conv, i32 noundef %flags, %struct.sockaddr* noundef bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 noundef 16) #13
  %conv2 = trunc i64 %call1 to i32
  ret i32 %conv2
}

declare i64 @sendto(i32 noundef, i8* noundef, i64 noundef, i32 noundef, %struct.sockaddr* noundef, i32 noundef) local_unnamed_addr #4

; Function Attrs: nounwind uwtable
define dso_local i32 @netlink_send(i16 noundef zeroext %type, i16 noundef zeroext %flags, i32 noundef %protocol, i32 noundef %seq, i8* nocapture noundef readonly %pkt, i64 noundef %pkt_len) local_unnamed_addr #0 {
entry:
  %sa = alloca %struct.sockaddr_nl, align 4
  %m = alloca %struct.msghdr, align 8
  %0 = bitcast %struct.sockaddr_nl* %sa to i8*
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %0) #13
  %1 = bitcast %struct.msghdr* %m to i8*
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %1) #13
  %conv = zext i16 %type to i32
  %conv1 = zext i16 %flags to i32
  %call = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.3, i64 0, i64 0), i32 noundef %conv, i32 noundef %conv1, i32 noundef %protocol, i32 noundef %seq, i64 noundef %pkt_len)
  call void @llvm.memset.p0i8.i64(i8* noundef nonnull align 8 dereferenceable(56) %1, i8 0, i64 56, i1 false)
  call void @llvm.memset.p0i8.i64(i8* noundef nonnull align 4 dereferenceable(12) %0, i8 0, i64 12, i1 false)
  %nl_family = getelementptr inbounds %struct.sockaddr_nl, %struct.sockaddr_nl* %sa, i64 0, i32 0
  store i16 16, i16* %nl_family, align 4, !tbaa !14
  %add = add i64 %pkt_len, 16
  %calloc = call i8* @calloc(i64 1, i64 %add)
  %add.ptr = getelementptr inbounds i8, i8* %calloc, i64 16
  tail call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %add.ptr, i8* align 1 %pkt, i64 %pkt_len, i1 false)
  %2 = bitcast i8* %calloc to %struct.nlmsghdr*
  %conv3 = trunc i64 %add to i32
  %nlmsg_len = getelementptr inbounds %struct.nlmsghdr, %struct.nlmsghdr* %2, i64 0, i32 0
  store i32 %conv3, i32* %nlmsg_len, align 4, !tbaa !16
  %nlmsg_type = getelementptr inbounds %struct.nlmsghdr, %struct.nlmsghdr* %2, i64 0, i32 1
  store i16 %type, i16* %nlmsg_type, align 4, !tbaa !18
  %nlmsg_flags = getelementptr inbounds %struct.nlmsghdr, %struct.nlmsghdr* %2, i64 0, i32 2
  store i16 %flags, i16* %nlmsg_flags, align 2, !tbaa !19
  %nlmsg_seq = getelementptr inbounds %struct.nlmsghdr, %struct.nlmsghdr* %2, i64 0, i32 3
  store i32 %seq, i32* %nlmsg_seq, align 4, !tbaa !20
  %call4 = tail call i32 @getpid() #13
  %nlmsg_pid = getelementptr inbounds %struct.nlmsghdr, %struct.nlmsghdr* %2, i64 0, i32 4
  store i32 %call4, i32* %nlmsg_pid, align 4, !tbaa !21
  %call5 = tail call i32 @socket(i32 noundef 16, i32 noundef 3, i32 noundef %protocol) #13
  %cmp = icmp slt i32 %call5, 0
  br i1 %cmp, label %if.then, label %if.end

if.then:                                          ; preds = %entry
  tail call void @perror(i8* noundef getelementptr inbounds ([7 x i8], [7 x i8]* @.str.4, i64 0, i64 0)) #14
  br label %cleanup30

if.end:                                           ; preds = %entry
  %3 = bitcast %struct.sockaddr_nl* %sa to %struct.sockaddr*
  %call7 = call i32 @bind(i32 noundef %call5, %struct.sockaddr* noundef nonnull %3, i32 noundef 12) #13
  %cmp8 = icmp slt i32 %call7, 0
  br i1 %cmp8, label %if.then10, label %if.end11

if.then10:                                        ; preds = %if.end
  call void @perror(i8* noundef getelementptr inbounds ([5 x i8], [5 x i8]* @.str.5, i64 0, i64 0)) #14
  br label %cleanup30

if.end11:                                         ; preds = %if.end
  %call12 = call i64 @sendto(i32 noundef %call5, i8* noundef nonnull %calloc, i64 noundef %add, i32 noundef 0, %struct.sockaddr* noundef nonnull %3, i32 noundef 12) #13
  %cmp13 = icmp slt i64 %call12, 0
  br i1 %cmp13, label %if.then15, label %if.end16

if.then15:                                        ; preds = %if.end11
  call void @perror(i8* noundef getelementptr inbounds ([7 x i8], [7 x i8]* @.str.6, i64 0, i64 0)) #14
  br label %cleanup30

if.end16:                                         ; preds = %if.end11
  call void @free(i8* noundef nonnull %calloc) #13
  %msg_iovlen = getelementptr inbounds %struct.msghdr, %struct.msghdr* %m, i64 0, i32 3
  store i64 1, i64* %msg_iovlen, align 8, !tbaa !22
  %call17 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 noundef 16) #13
  %msg_iov = getelementptr inbounds %struct.msghdr, %struct.msghdr* %m, i64 0, i32 2
  %4 = bitcast %struct.iovec** %msg_iov to i8**
  store i8* %call17, i8** %4, align 8, !tbaa !26
  %call18 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 noundef 4096) #13
  %.cast = bitcast i8* %call17 to %struct.iovec*
  %iov_base = getelementptr inbounds %struct.iovec, %struct.iovec* %.cast, i64 0, i32 0
  store i8* %call18, i8** %iov_base, align 8, !tbaa !27
  %iov_len = getelementptr inbounds %struct.iovec, %struct.iovec* %.cast, i64 0, i32 1
  store i64 4096, i64* %iov_len, align 8, !tbaa !29
  %call21 = call i64 @recvmsg(i32 noundef %call5, %struct.msghdr* noundef nonnull %m, i32 noundef 0) #13
  %5 = load %struct.iovec*, %struct.iovec** %msg_iov, align 8, !tbaa !26
  %iov_base27 = getelementptr inbounds %struct.iovec, %struct.iovec* %5, i64 0, i32 0
  %6 = load i8*, i8** %iov_base27, align 8, !tbaa !27
  call void @free(i8* noundef %6) #13
  %call28 = call i32 @close(i32 noundef %call5) #13
  br label %cleanup30

cleanup30:                                        ; preds = %if.then15, %if.end16, %if.then10, %if.then
  %retval.1 = phi i32 [ -1, %if.then ], [ -1, %if.then10 ], [ -1, %if.then15 ], [ 0, %if.end16 ]
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %1) #13
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %0) #13
  ret i32 %retval.1
}

; Function Attrs: argmemonly mustprogress nofree nosync nounwind willreturn
declare void @llvm.lifetime.start.p0i8(i64 immarg, i8* nocapture) #5

; Function Attrs: inaccessiblememonly mustprogress nofree nounwind willreturn
declare noalias noundef i8* @malloc(i64 noundef) local_unnamed_addr #6

; Function Attrs: argmemonly mustprogress nofree nounwind willreturn
declare void @llvm.memcpy.p0i8.p0i8.i64(i8* noalias nocapture writeonly, i8* noalias nocapture readonly, i64, i1 immarg) #7

; Function Attrs: nounwind
declare i32 @getpid() local_unnamed_addr #2

; Function Attrs: nofree nounwind
declare void @perror(i8* nocapture noundef readonly) local_unnamed_addr #1

; Function Attrs: nounwind
declare i32 @bind(i32 noundef, %struct.sockaddr* noundef, i32 noundef) local_unnamed_addr #2

; Function Attrs: inaccessiblemem_or_argmemonly mustprogress nounwind willreturn
declare void @free(i8* nocapture noundef) local_unnamed_addr #8

declare i64 @recvmsg(i32 noundef, %struct.msghdr* noundef, i32 noundef) local_unnamed_addr #4

; Function Attrs: argmemonly mustprogress nofree nosync nounwind willreturn
declare void @llvm.lifetime.end.p0i8(i64 immarg, i8* nocapture) #5

; Function Attrs: nounwind uwtable
define dso_local i32 @send_netlink_packet(i8* noundef readonly %blob, i32 noundef %blob_size) local_unnamed_addr #0 {
entry:
  %cmp = icmp eq i8* %blob, null
  %cmp1 = icmp ult i32 %blob_size, 16
  %or.cond = or i1 %cmp, %cmp1
  br i1 %or.cond, label %cleanup, label %if.end3

if.end3:                                          ; preds = %entry
  %packet_size.0.add.ptr5.sroa_idx = getelementptr inbounds i8, i8* %blob, i64 12
  %packet_size.0.add.ptr5.sroa_cast = bitcast i8* %packet_size.0.add.ptr5.sroa_idx to i32*
  %packet_size.0.copyload = load i32, i32* %packet_size.0.add.ptr5.sroa_cast, align 1
  %sub = add i32 %blob_size, -16
  %cmp6 = icmp ult i32 %sub, %packet_size.0.copyload
  br i1 %cmp6, label %cleanup, label %if.end8

if.end8:                                          ; preds = %if.end3
  %protocol.0.add.ptr4.sroa_idx = getelementptr inbounds i8, i8* %blob, i64 8
  %protocol.0.add.ptr4.sroa_cast = bitcast i8* %protocol.0.add.ptr4.sroa_idx to i32*
  %protocol.0.copyload = load i32, i32* %protocol.0.add.ptr4.sroa_cast, align 1
  %msg_flags.0.add.ptr.sroa_idx = getelementptr inbounds i8, i8* %blob, i64 4
  %msg_flags.0.add.ptr.sroa_cast = bitcast i8* %msg_flags.0.add.ptr.sroa_idx to i32*
  %msg_flags.0.copyload = load i32, i32* %msg_flags.0.add.ptr.sroa_cast, align 1
  %msg_type.0..sroa_cast = bitcast i8* %blob to i32*
  %msg_type.0.copyload = load i32, i32* %msg_type.0..sroa_cast, align 1
  %conv = trunc i32 %msg_type.0.copyload to i16
  %conv9 = trunc i32 %msg_flags.0.copyload to i16
  %call = tail call i64 @time(i64* noundef null) #13
  %conv10 = trunc i64 %call to i32
  %add.ptr11 = getelementptr inbounds i8, i8* %blob, i64 16
  %conv12 = zext i32 %packet_size.0.copyload to i64
  %call13 = tail call i32 @netlink_send(i16 noundef zeroext %conv, i16 noundef zeroext %conv9, i32 noundef %protocol.0.copyload, i32 noundef %conv10, i8* noundef nonnull %add.ptr11, i64 noundef %conv12)
  %cmp14 = icmp slt i32 %call13, 0
  br i1 %cmp14, label %cleanup, label %if.end17

if.end17:                                         ; preds = %if.end8
  %add18 = add i32 %packet_size.0.copyload, 16
  %call19 = tail call i32 @sleep(i32 noundef 2) #13
  br label %cleanup

cleanup:                                          ; preds = %if.end8, %if.end3, %entry, %if.end17
  %retval.0 = phi i32 [ %add18, %if.end17 ], [ -1, %entry ], [ -1, %if.end3 ], [ -1, %if.end8 ]
  ret i32 %retval.0
}

; Function Attrs: nounwind
declare i64 @time(i64* noundef) local_unnamed_addr #2

declare i32 @sleep(i32 noundef) local_unnamed_addr #4

; Function Attrs: nounwind uwtable
define dso_local i32 @harness(i8* noundef %blob, i32 noundef %blob_size) local_unnamed_addr #0 {
entry:
  %cmp = icmp eq i8* %blob, null
  br i1 %cmp, label %cleanup50, label %if.end

if.end:                                           ; preds = %entry
  %call.i = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([70 x i8], [70 x i8]* @.str, i64 0, i64 0), i32 noundef 2, i32 noundef 2, i32 noundef 17, i32 noundef 6118) #13
  %call1.i = tail call i32 @socket(i32 noundef 2, i32 noundef 2, i32 noundef 17) #13
  store i32 %call1.i, i32* @g_sockfd, align 4, !tbaa !5
  %cmp.i = icmp slt i32 %call1.i, 0
  br i1 %cmp.i, label %setup_socket.exit.thread, label %if.end.i

if.end.i:                                         ; preds = %if.end
  tail call void @llvm.memset.p0i8.i64(i8* noundef nonnull align 4 dereferenceable(16) bitcast (i32* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2, i32 0) to i8*), i8 0, i64 12, i1 false) #13
  store i16 2, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 0), align 4, !tbaa !9
  store i16 -6633, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 1), align 2, !tbaa !13
  %call5.i = tail call i32 @inet_aton(i8* noundef getelementptr inbounds ([10 x i8], [10 x i8]* @.str.1, i64 0, i64 0), %struct.in_addr* noundef getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2)) #13
  %cmp6.i = icmp eq i32 %call5.i, 0
  br i1 %cmp6.i, label %if.then8.i, label %setup_socket.exit

if.then8.i:                                       ; preds = %if.end.i
  %0 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %call9.i = tail call i32 @close(i32 noundef %0) #13
  br label %setup_socket.exit.thread

setup_socket.exit.thread:                         ; preds = %if.end, %if.then8.i
  store i32 -1, i32* @g_sockfd, align 4, !tbaa !5
  br label %cleanup50

setup_socket.exit:                                ; preds = %if.end.i
  %cmp4 = icmp ult i32 %blob_size, 4
  br i1 %cmp4, label %cleanup50, label %if.end6

if.end6:                                          ; preds = %setup_socket.exit
  %command_count.0..sroa_cast = bitcast i8* %blob to i32*
  %command_count.0.copyload = load i32, i32* %command_count.0..sroa_cast, align 1
  %call7 = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([30 x i8], [30 x i8]* @.str.7, i64 0, i64 0), i32 noundef %command_count.0.copyload)
  %cmp8128.not = icmp eq i32 %command_count.0.copyload, 0
  br i1 %cmp8128.not, label %for.end.critedge, label %for.body

for.body:                                         ; preds = %if.end6, %for.inc
  %i.0130 = phi i32 [ %inc, %for.inc ], [ 0, %if.end6 ]
  %index.0129 = phi i32 [ %index.1, %for.inc ], [ 4, %if.end6 ]
  %sub = sub i32 %blob_size, %index.0129
  %cmp9 = icmp ult i32 %sub, 4
  br i1 %cmp9, label %cleanup50, label %if.end11

if.end11:                                         ; preds = %for.body
  %idx.ext = sext i32 %index.0129 to i64
  %add.ptr = getelementptr inbounds i8, i8* %blob, i64 %idx.ext
  %command.0.add.ptr.sroa_cast = bitcast i8* %add.ptr to i32*
  %command.0.copyload = load i32, i32* %command.0.add.ptr.sroa_cast, align 1
  %add12 = add nsw i32 %index.0129, 4
  switch i32 %command.0.copyload, label %sw.default [
    i32 1, label %sw.bb
    i32 2, label %sw.bb37
  ]

sw.bb:                                            ; preds = %if.end11
  %sub13 = sub i32 %blob_size, %add12
  %cmp14 = icmp ult i32 %sub13, 8
  br i1 %cmp14, label %if.then15, label %if.end17

if.then15:                                        ; preds = %sw.bb
  %1 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %call16 = tail call i32 @close(i32 noundef %1) #13
  br label %cleanup50

if.end17:                                         ; preds = %sw.bb
  %idx.ext18 = sext i32 %add12 to i64
  %add.ptr19 = getelementptr inbounds i8, i8* %blob, i64 %idx.ext18
  %packet_size.0.add.ptr19.sroa_cast = bitcast i8* %add.ptr19 to i32*
  %packet_size.0.copyload = load i32, i32* %packet_size.0.add.ptr19.sroa_cast, align 1
  %add23 = add nsw i32 %index.0129, 12
  %sub24 = sub i32 %blob_size, %add23
  %cmp25 = icmp ult i32 %sub24, %packet_size.0.copyload
  br i1 %cmp25, label %if.then26, label %if.end28

if.then26:                                        ; preds = %if.end17
  %2 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %call27 = tail call i32 @close(i32 noundef %2) #13
  br label %cleanup50

if.end28:                                         ; preds = %if.end17
  %flags.0.add.ptr22.sroa_idx = getelementptr inbounds i8, i8* %add.ptr19, i64 4
  %flags.0.add.ptr22.sroa_cast = bitcast i8* %flags.0.add.ptr22.sroa_idx to i32*
  %flags.0.copyload = load i32, i32* %flags.0.add.ptr22.sroa_cast, align 1
  %idx.ext29 = sext i32 %add23 to i64
  %add.ptr30 = getelementptr inbounds i8, i8* %blob, i64 %idx.ext29
  %call.i111 = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.2, i64 0, i64 0), i32 noundef %flags.0.copyload, i32 noundef %packet_size.0.copyload) #13
  %3 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %conv.i = zext i32 %packet_size.0.copyload to i64
  %call1.i112 = tail call i64 @sendto(i32 noundef %3, i8* noundef nonnull %add.ptr30, i64 noundef %conv.i, i32 noundef %flags.0.copyload, %struct.sockaddr* noundef bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 noundef 16) #13
  %4 = and i64 %call1.i112, 2147483648
  %cmp32.not = icmp eq i64 %4, 0
  br i1 %cmp32.not, label %if.end35, label %if.then33

if.then33:                                        ; preds = %if.end28
  %5 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %call34 = tail call i32 @close(i32 noundef %5) #13
  br label %cleanup50

if.end35:                                         ; preds = %if.end28
  %add36 = add i32 %packet_size.0.copyload, %add23
  br label %for.inc

sw.bb37:                                          ; preds = %if.end11
  %idx.ext38 = sext i32 %add12 to i64
  %add.ptr39 = getelementptr inbounds i8, i8* %blob, i64 %idx.ext38
  %sub40 = sub i32 %blob_size, %add12
  %cmp1.i = icmp ult i32 %sub40, 16
  br i1 %cmp1.i, label %if.then43, label %if.end3.i

if.end3.i:                                        ; preds = %sw.bb37
  %packet_size.0.add.ptr5.sroa_idx.i = getelementptr inbounds i8, i8* %add.ptr39, i64 12
  %packet_size.0.add.ptr5.sroa_cast.i = bitcast i8* %packet_size.0.add.ptr5.sroa_idx.i to i32*
  %packet_size.0.copyload.i = load i32, i32* %packet_size.0.add.ptr5.sroa_cast.i, align 1
  %sub.i = add i32 %sub40, -16
  %cmp6.i114 = icmp ult i32 %sub.i, %packet_size.0.copyload.i
  br i1 %cmp6.i114, label %if.then43, label %if.end8.i

if.end8.i:                                        ; preds = %if.end3.i
  %protocol.0.add.ptr4.sroa_idx.i = getelementptr inbounds i8, i8* %add.ptr39, i64 8
  %protocol.0.add.ptr4.sroa_cast.i = bitcast i8* %protocol.0.add.ptr4.sroa_idx.i to i32*
  %protocol.0.copyload.i = load i32, i32* %protocol.0.add.ptr4.sroa_cast.i, align 1
  %msg_flags.0.add.ptr.sroa_idx.i = getelementptr inbounds i8, i8* %add.ptr39, i64 4
  %msg_flags.0.add.ptr.sroa_cast.i = bitcast i8* %msg_flags.0.add.ptr.sroa_idx.i to i32*
  %msg_flags.0.copyload.i = load i32, i32* %msg_flags.0.add.ptr.sroa_cast.i, align 1
  %msg_type.0..sroa_cast.i = bitcast i8* %add.ptr39 to i32*
  %msg_type.0.copyload.i = load i32, i32* %msg_type.0..sroa_cast.i, align 1
  %conv.i115 = trunc i32 %msg_type.0.copyload.i to i16
  %conv9.i = trunc i32 %msg_flags.0.copyload.i to i16
  %call.i116 = tail call i64 @time(i64* noundef null) #13
  %conv10.i = trunc i64 %call.i116 to i32
  %add.ptr11.i = getelementptr inbounds i8, i8* %add.ptr39, i64 16
  %conv12.i = zext i32 %packet_size.0.copyload.i to i64
  %call13.i = tail call i32 @netlink_send(i16 noundef zeroext %conv.i115, i16 noundef zeroext %conv9.i, i32 noundef %protocol.0.copyload.i, i32 noundef %conv10.i, i8* noundef nonnull %add.ptr11.i, i64 noundef %conv12.i) #13
  %cmp14.i = icmp slt i32 %call13.i, 0
  br i1 %cmp14.i, label %if.then43, label %send_netlink_packet.exit

send_netlink_packet.exit:                         ; preds = %if.end8.i
  %add18.i = add i32 %packet_size.0.copyload.i, 16
  %call19.i = tail call i32 @sleep(i32 noundef 2) #13
  %cmp42 = icmp slt i32 %add18.i, 0
  br i1 %cmp42, label %if.then43, label %if.end45

if.then43:                                        ; preds = %if.end8.i, %if.end3.i, %sw.bb37, %send_netlink_packet.exit
  %puts106 = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([28 x i8], [28 x i8]* @str.14, i64 0, i64 0))
  br label %cleanup50

if.end45:                                         ; preds = %send_netlink_packet.exit
  %add46 = add nsw i32 %add18.i, %add12
  br label %for.inc

sw.default:                                       ; preds = %if.end11
  %call47 = tail call i32 (i8*, ...) @printf(i8* noundef nonnull dereferenceable(1) getelementptr inbounds ([29 x i8], [29 x i8]* @.str.9, i64 0, i64 0), i32 noundef %command.0.copyload)
  br label %cleanup50

for.inc:                                          ; preds = %if.end35, %if.end45
  %index.1 = phi i32 [ %add46, %if.end45 ], [ %add36, %if.end35 ]
  %inc = add nuw i32 %i.0130, 1
  %exitcond.not = icmp eq i32 %inc, %command_count.0.copyload
  br i1 %exitcond.not, label %for.end.critedge, label %for.body, !llvm.loop !30

for.end.critedge:                                 ; preds = %for.inc, %if.end6
  %puts = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([25 x i8], [25 x i8]* @str, i64 0, i64 0))
  %6 = load i32, i32* @g_sockfd, align 4, !tbaa !5
  %call49 = tail call i32 @close(i32 noundef %6) #13
  br label %cleanup50

cleanup50:                                        ; preds = %for.body, %setup_socket.exit.thread, %if.then15, %if.then26, %if.then33, %if.then43, %sw.default, %setup_socket.exit, %entry, %for.end.critedge
  ret i32 -1
}

; Function Attrs: nounwind uwtable
define dso_local i32 @main(i32 noundef %argc, i8** nocapture noundef readonly %argv) local_unnamed_addr #0 {
entry:
  %st = alloca %struct.stat, align 8
  %0 = bitcast %struct.stat* %st to i8*
  call void @llvm.lifetime.start.p0i8(i64 144, i8* nonnull %0) #13
  %cmp = icmp slt i32 %argc, 2
  br i1 %cmp, label %if.then, label %if.end

if.then:                                          ; preds = %entry
  %puts31 = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([10 x i8], [10 x i8]* @str.17, i64 0, i64 0))
  br label %cleanup

if.end:                                           ; preds = %entry
  %arrayidx = getelementptr inbounds i8*, i8** %argv, i64 1
  %1 = load i8*, i8** %arrayidx, align 8, !tbaa !32
  %call1 = call i32 @stat(i8* noundef %1, %struct.stat* noundef nonnull %st) #13
  %cmp2.not = icmp eq i32 %call1, 0
  br i1 %cmp2.not, label %if.end5, label %if.then3

if.then3:                                         ; preds = %if.end
  %puts30 = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([20 x i8], [20 x i8]* @str.16, i64 0, i64 0))
  br label %cleanup

if.end5:                                          ; preds = %if.end
  %2 = load i8*, i8** %arrayidx, align 8, !tbaa !32
  %call7 = tail call i32 (i8*, i32, ...) @open(i8* noundef %2, i32 noundef 0) #13
  %cmp8 = icmp slt i32 %call7, 0
  br i1 %cmp8, label %if.then9, label %if.end11

if.then9:                                         ; preds = %if.end5
  %puts = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([28 x i8], [28 x i8]* @str.15, i64 0, i64 0))
  br label %cleanup

if.end11:                                         ; preds = %if.end5
  %st_size = getelementptr inbounds %struct.stat, %struct.stat* %st, i64 0, i32 8
  %3 = load i64, i64* %st_size, align 8, !tbaa !33
  %call12 = tail call noalias i8* @malloc(i64 noundef %3) #13
  %cmp13 = icmp eq i8* %call12, null
  br i1 %cmp13, label %cleanup, label %if.end15

if.end15:                                         ; preds = %if.end11
  %call17 = tail call i64 @read(i32 noundef %call7, i8* noundef nonnull %call12, i64 noundef %3) #13
  %call18 = tail call i32 @close(i32 noundef %call7) #13
  %conv = trunc i64 %3 to i32
  %call20 = tail call i32 @harness(i8* noundef nonnull %call12, i32 noundef %conv)
  br label %cleanup

cleanup:                                          ; preds = %if.end11, %if.end15, %if.then9, %if.then3, %if.then
  %retval.0 = phi i32 [ -1, %if.then ], [ -1, %if.then3 ], [ -1, %if.then9 ], [ 0, %if.end15 ], [ 0, %if.end11 ]
  call void @llvm.lifetime.end.p0i8(i64 144, i8* nonnull %0) #13
  ret i32 %retval.0
}

; Function Attrs: nofree nounwind
declare noundef i32 @stat(i8* nocapture noundef readonly, %struct.stat* nocapture noundef) local_unnamed_addr #1

; Function Attrs: nofree
declare noundef i32 @open(i8* nocapture noundef readonly, i32 noundef, ...) local_unnamed_addr #9

; Function Attrs: nofree
declare noundef i64 @read(i32 noundef, i8* nocapture noundef, i64 noundef) local_unnamed_addr #9

; Function Attrs: nofree nosync nounwind readnone speculatable willreturn
declare i16 @llvm.bswap.i16(i16) #10

; Function Attrs: nofree nounwind
declare noundef i32 @puts(i8* nocapture noundef readonly) local_unnamed_addr #11

; Function Attrs: inaccessiblememonly nofree nounwind willreturn
declare noalias noundef i8* @calloc(i64 noundef, i64 noundef) local_unnamed_addr #12

attributes #0 = { nounwind uwtable "frame-pointer"="none" "min-legal-vector-width"="0" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #1 = { nofree nounwind "frame-pointer"="none" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #2 = { nounwind "frame-pointer"="none" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #3 = { argmemonly mustprogress nofree nounwind willreturn writeonly }
attributes #4 = { "frame-pointer"="none" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #5 = { argmemonly mustprogress nofree nosync nounwind willreturn }
attributes #6 = { inaccessiblememonly mustprogress nofree nounwind willreturn "frame-pointer"="none" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #7 = { argmemonly mustprogress nofree nounwind willreturn }
attributes #8 = { inaccessiblemem_or_argmemonly mustprogress nounwind willreturn "frame-pointer"="none" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #9 = { nofree "frame-pointer"="none" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "tune-cpu"="generic" }
attributes #10 = { nofree nosync nounwind readnone speculatable willreturn }
attributes #11 = { nofree nounwind }
attributes #12 = { inaccessiblememonly nofree nounwind willreturn }
attributes #13 = { nounwind }
attributes #14 = { cold }

!llvm.module.flags = !{!0, !1, !2, !3}
!llvm.ident = !{!4}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{i32 7, !"PIC Level", i32 2}
!2 = !{i32 7, !"PIE Level", i32 2}
!3 = !{i32 7, !"uwtable", i32 1}
!4 = !{!"Ubuntu clang version 14.0.0-1ubuntu1.1"}
!5 = !{!6, !6, i64 0}
!6 = !{!"int", !7, i64 0}
!7 = !{!"omnipotent char", !8, i64 0}
!8 = !{!"Simple C/C++ TBAA"}
!9 = !{!10, !11, i64 0}
!10 = !{!"sockaddr_in", !11, i64 0, !11, i64 2, !12, i64 4, !7, i64 8}
!11 = !{!"short", !7, i64 0}
!12 = !{!"in_addr", !6, i64 0}
!13 = !{!10, !11, i64 2}
!14 = !{!15, !11, i64 0}
!15 = !{!"sockaddr_nl", !11, i64 0, !11, i64 2, !6, i64 4, !6, i64 8}
!16 = !{!17, !6, i64 0}
!17 = !{!"nlmsghdr", !6, i64 0, !11, i64 4, !11, i64 6, !6, i64 8, !6, i64 12}
!18 = !{!17, !11, i64 4}
!19 = !{!17, !11, i64 6}
!20 = !{!17, !6, i64 8}
!21 = !{!17, !6, i64 12}
!22 = !{!23, !25, i64 24}
!23 = !{!"msghdr", !24, i64 0, !6, i64 8, !24, i64 16, !25, i64 24, !24, i64 32, !25, i64 40, !6, i64 48}
!24 = !{!"any pointer", !7, i64 0}
!25 = !{!"long", !7, i64 0}
!26 = !{!23, !24, i64 16}
!27 = !{!28, !24, i64 0}
!28 = !{!"iovec", !24, i64 0, !25, i64 8}
!29 = !{!28, !25, i64 8}
!30 = distinct !{!30, !31}
!31 = !{!"llvm.loop.mustprogress"}
!32 = !{!24, !24, i64 0}
!33 = !{!34, !25, i64 48}
!34 = !{!"stat", !25, i64 0, !25, i64 8, !25, i64 16, !6, i64 24, !6, i64 28, !6, i64 32, !6, i64 36, !25, i64 40, !25, i64 48, !25, i64 56, !25, i64 64, !35, i64 72, !35, i64 88, !35, i64 104, !7, i64 120}
!35 = !{!"timespec", !25, i64 0, !25, i64 8}
