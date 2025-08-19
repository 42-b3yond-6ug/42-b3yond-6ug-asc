; ModuleID = 'harness_inlined.c'
source_filename = "harness_inlined.c"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
target triple = "x86_64-unknown-linux-gnu"

%struct.sockaddr_in = type { i16, i16, %struct.in_addr, [8 x i8] }
%struct.in_addr = type { i32 }
%struct.sockaddr_nl = type { i16, i16, i32, i32 }
%struct.msghdr = type { i8*, i32, %struct.iovec*, i64, i8*, i64, i32 }
%struct.iovec = type { i8*, i64 }
%struct.sockaddr = type { i16, [14 x i8] }
%struct.stat = type { i64, i64, i64, i32, i32, i32, i32, i64, i64, i64, i64, %struct.timespec, %struct.timespec, %struct.timespec, [3 x i64] }
%struct.timespec = type { i64, i64 }

@g_sockfd = dso_local local_unnamed_addr global i32 -1, align 4
@.str = private unnamed_addr constant [70 x i8] c"[INFO] Opening socket with Domain: %d Type: %d Protocol: %d Port: %d\0A\00", align 1
@g_sockaddr = dso_local global %struct.sockaddr_in zeroinitializer, align 4
@.str.1 = private unnamed_addr constant [10 x i8] c"127.0.0.1\00", align 1
@.str.2 = private unnamed_addr constant [30 x i8] c"[INFO] Executing %d commands\0A\00", align 1
@.str.4 = private unnamed_addr constant [29 x i8] c"[ERROR] Unknown command: %x\0A\00", align 1
@.str.9 = private unnamed_addr constant [40 x i8] c"[INFO] Sending data flags: %x size: %x\0A\00", align 1
@.str.10 = private unnamed_addr constant [71 x i8] c"[INFO] Sending netlink type: %x flags: %x prot: %x seq %x pktlen: %lx\0A\00", align 1
@.str.11 = private unnamed_addr constant [7 x i8] c"socket\00", align 1
@.str.12 = private unnamed_addr constant [5 x i8] c"bind\00", align 1
@.str.13 = private unnamed_addr constant [7 x i8] c"sendto\00", align 1
@str = private unnamed_addr constant [25 x i8] c"[INFO] Sending completed\00", align 1
@str.14 = private unnamed_addr constant [28 x i8] c"send_netlink_packet() error\00", align 1
@str.15 = private unnamed_addr constant [28 x i8] c"[ERROR] Failed to open file\00", align 1
@str.16 = private unnamed_addr constant [20 x i8] c"Failed to stat file\00", align 1
@str.17 = private unnamed_addr constant [10 x i8] c"Need file\00", align 1

; Function Attrs: nounwind uwtable
define dso_local i32 @setup_socket(i32 %0, i32 %1, i32 %2, i16 zeroext %3) local_unnamed_addr #0 {
  %5 = zext i16 %3 to i32
  %6 = tail call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([70 x i8], [70 x i8]* @.str, i64 0, i64 0), i32 %0, i32 %1, i32 %2, i32 %5)
  %7 = tail call i32 @socket(i32 %0, i32 %1, i32 %2) #9
  store i32 %7, i32* @g_sockfd, align 4, !tbaa !2
  %8 = icmp slt i32 %7, 0
  br i1 %8, label %17, label %9

9:                                                ; preds = %4
  tail call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(16) bitcast (i32* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2, i32 0) to i8*), i8 0, i64 12, i1 false)
  %10 = trunc i32 %0 to i16
  store i16 %10, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 0), align 4, !tbaa !6
  %11 = tail call i16 @llvm.bswap.i16(i16 %3) #9
  store i16 %11, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 1), align 2, !tbaa !10
  %12 = tail call i32 @inet_aton(i8* getelementptr inbounds ([10 x i8], [10 x i8]* @.str.1, i64 0, i64 0), %struct.in_addr* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2)) #9
  %13 = icmp eq i32 %12, 0
  br i1 %13, label %14, label %18

14:                                               ; preds = %9
  %15 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %16 = tail call i32 @close(i32 %15) #9
  br label %17

17:                                               ; preds = %4, %14
  store i32 -1, i32* @g_sockfd, align 4, !tbaa !2
  br label %18

18:                                               ; preds = %17, %9
  %19 = phi i32 [ 0, %9 ], [ -1, %17 ]
  ret i32 %19
}

; Function Attrs: nofree nounwind
declare dso_local i32 @printf(i8* nocapture readonly, ...) local_unnamed_addr #1

; Function Attrs: nounwind
declare dso_local i32 @socket(i32, i32, i32) local_unnamed_addr #2

; Function Attrs: argmemonly nounwind willreturn writeonly
declare void @llvm.memset.p0i8.i64(i8* nocapture writeonly, i8, i64, i1 immarg) #3

; Function Attrs: nounwind
declare dso_local i32 @inet_aton(i8*, %struct.in_addr*) local_unnamed_addr #2

declare dso_local i32 @close(i32) local_unnamed_addr #4

; Function Attrs: nounwind uwtable
define dso_local i32 @harness(i8* %0, i32 %1) local_unnamed_addr #0 {
  %3 = alloca %struct.sockaddr_nl, align 4
  %4 = alloca %struct.msghdr, align 8
  %5 = icmp eq i8* %0, null
  br i1 %5, label %159, label %6

6:                                                ; preds = %2
  %7 = tail call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([70 x i8], [70 x i8]* @.str, i64 0, i64 0), i32 2, i32 2, i32 17, i32 6118) #9
  %8 = tail call i32 @socket(i32 2, i32 2, i32 17) #9
  store i32 %8, i32* @g_sockfd, align 4, !tbaa !2
  %9 = icmp slt i32 %8, 0
  br i1 %9, label %10, label %11

10:                                               ; preds = %6
  store i32 -1, i32* @g_sockfd, align 4, !tbaa !2
  br label %159

11:                                               ; preds = %6
  tail call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(16) bitcast (i32* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2, i32 0) to i8*), i8 0, i64 12, i1 false) #9
  store i16 2, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 0), align 4, !tbaa !6
  store i16 -6633, i16* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 1), align 2, !tbaa !10
  %12 = tail call i32 @inet_aton(i8* getelementptr inbounds ([10 x i8], [10 x i8]* @.str.1, i64 0, i64 0), %struct.in_addr* getelementptr inbounds (%struct.sockaddr_in, %struct.sockaddr_in* @g_sockaddr, i64 0, i32 2)) #9
  %13 = icmp eq i32 %12, 0
  br i1 %13, label %14, label %17

14:                                               ; preds = %11
  %15 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %16 = tail call i32 @close(i32 %15) #9
  store i32 -1, i32* @g_sockfd, align 4, !tbaa !2
  br label %159

17:                                               ; preds = %11
  %18 = icmp ult i32 %1, 4
  br i1 %18, label %159, label %19

19:                                               ; preds = %17
  %20 = bitcast i8* %0 to i32*
  %21 = load i32, i32* %20, align 1
  %22 = tail call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([30 x i8], [30 x i8]* @.str.2, i64 0, i64 0), i32 %21)
  %23 = icmp eq i32 %21, 0
  br i1 %23, label %155, label %24

24:                                               ; preds = %19
  %25 = bitcast %struct.sockaddr_nl* %3 to i8*
  %26 = bitcast %struct.msghdr* %4 to i8*
  %27 = getelementptr inbounds %struct.sockaddr_nl, %struct.sockaddr_nl* %3, i64 0, i32 0
  %28 = bitcast %struct.sockaddr_nl* %3 to %struct.sockaddr*
  %29 = getelementptr inbounds %struct.msghdr, %struct.msghdr* %4, i64 0, i32 3
  %30 = getelementptr inbounds %struct.msghdr, %struct.msghdr* %4, i64 0, i32 2
  %31 = bitcast %struct.iovec** %30 to i8**
  br label %32

32:                                               ; preds = %1101, %24
  %33 = phi i32 [ 0, %24 ], [ %1103, %1101 ]
  %34 = phi i32 [ 4, %24 ], [ %1102, %1101 ]
  %35 = sub i32 %1, %34
  %36 = icmp ult i32 %35, 4
  br i1 %36, label %159, label %37

37:                                               ; preds = %32
  %38 = sext i32 %34 to i64
  %39 = getelementptr inbounds i8, i8* %0, i64 %38
  %40 = bitcast i8* %39 to i32*
  %41 = load i32, i32* %40, align 1
  %42 = add nsw i32 %34, 4
  switch i32 %41, label %148 [
    i32 0, label %43
    i32 1, label %77
  ]

43:                                               ; preds = %37
  %44 = sub i32 %1, %42
  %45 = icmp ult i32 %44, 8
  br i1 %45, label %46, label %49

46:                                               ; preds = %1076, %971, %866, %761, %656, %551, %446, %341, %236, %43
  %47 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %48 = call i32 @close(i32 %47) #9
  br label %159

49:                                               ; preds = %43
  %50 = sext i32 %42 to i64
  %51 = getelementptr inbounds i8, i8* %0, i64 %50
  %52 = bitcast i8* %51 to i32*
  %53 = load i32, i32* %52, align 1
  %54 = add nsw i32 %34, 12
  %55 = sub i32 %1, %54
  %56 = icmp ult i32 %55, %53
  br i1 %56, label %57, label %60

57:                                               ; preds = %1079, %974, %869, %764, %659, %554, %449, %344, %239, %49
  %58 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %59 = call i32 @close(i32 %58) #9
  br label %159

60:                                               ; preds = %49
  %61 = getelementptr inbounds i8, i8* %51, i64 4
  %62 = bitcast i8* %61 to i32*
  %63 = load i32, i32* %62, align 1
  %64 = sext i32 %54 to i64
  %65 = getelementptr inbounds i8, i8* %0, i64 %64
  %66 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %63, i32 %53) #9
  %67 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %68 = zext i32 %53 to i64
  %69 = call i64 @sendto(i32 %67, i8* nonnull %65, i64 %68, i32 %63, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %70 = trunc i64 %69 to i32
  %71 = icmp slt i32 %70, 0
  br i1 %71, label %72, label %75

72:                                               ; preds = %1087, %982, %877, %772, %667, %562, %457, %352, %247, %60
  %73 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %74 = call i32 @close(i32 %73) #9
  br label %159

75:                                               ; preds = %60
  %76 = add i32 %53, %54
  br label %151

77:                                               ; preds = %37
  %78 = sext i32 %42 to i64
  %79 = getelementptr inbounds i8, i8* %0, i64 %78
  %80 = sub i32 %1, %42
  %81 = icmp ult i32 %80, 16
  br i1 %81, label %144, label %82

82:                                               ; preds = %77
  %83 = getelementptr inbounds i8, i8* %79, i64 12
  %84 = bitcast i8* %83 to i32*
  %85 = load i32, i32* %84, align 1
  %86 = add i32 %80, -16
  %87 = icmp ult i32 %86, %85
  br i1 %87, label %144, label %88

88:                                               ; preds = %82
  %89 = getelementptr inbounds i8, i8* %79, i64 8
  %90 = bitcast i8* %89 to i32*
  %91 = load i32, i32* %90, align 1
  %92 = getelementptr inbounds i8, i8* %79, i64 4
  %93 = bitcast i8* %92 to i32*
  %94 = load i32, i32* %93, align 1
  %95 = bitcast i8* %79 to i32*
  %96 = load i32, i32* %95, align 1
  %97 = trunc i32 %96 to i16
  %98 = trunc i32 %94 to i16
  %99 = call i64 @time(i64* null) #9
  %100 = trunc i64 %99 to i32
  %101 = getelementptr inbounds i8, i8* %79, i64 16
  %102 = zext i32 %85 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %103 = and i32 %96, 65535
  %104 = and i32 %94, 65535
  %105 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %103, i32 %104, i32 %91, i32 %100, i64 %102) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %106 = add nuw nsw i64 %102, 16
  %107 = call noalias i8* @malloc(i64 %106) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %107, i8 0, i64 %106, i1 false) #9
  %108 = getelementptr inbounds i8, i8* %107, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %108, i8* nonnull align 1 %101, i64 %102, i1 false) #9
  %109 = trunc i64 %106 to i32
  %110 = bitcast i8* %107 to i32*
  store i32 %109, i32* %110, align 4, !tbaa !13
  %111 = getelementptr inbounds i8, i8* %107, i64 4
  %112 = bitcast i8* %111 to i16*
  store i16 %97, i16* %112, align 4, !tbaa !15
  %113 = getelementptr inbounds i8, i8* %107, i64 6
  %114 = bitcast i8* %113 to i16*
  store i16 %98, i16* %114, align 2, !tbaa !16
  %115 = getelementptr inbounds i8, i8* %107, i64 8
  %116 = bitcast i8* %115 to i32*
  store i32 %100, i32* %116, align 4, !tbaa !17
  %117 = call i32 @getpid() #9
  %118 = getelementptr inbounds i8, i8* %107, i64 12
  %119 = bitcast i8* %118 to i32*
  store i32 %117, i32* %119, align 4, !tbaa !18
  %120 = call i32 @socket(i32 16, i32 3, i32 %91) #9
  %121 = icmp slt i32 %120, 0
  br i1 %121, label %128, label %122

122:                                              ; preds = %88
  %123 = call i32 @bind(i32 %120, %struct.sockaddr* nonnull %28, i32 12) #9
  %124 = icmp slt i32 %123, 0
  br i1 %124, label %128, label %125

125:                                              ; preds = %122
  %126 = call i64 @sendto(i32 %120, i8* %107, i64 %106, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %127 = icmp slt i64 %126, 0
  br i1 %127, label %128, label %130

128:                                              ; preds = %125, %217, %322, %427, %532, %637, %742, %847, %952, %1057, %122, %214, %319, %424, %529, %634, %739, %844, %949, %1054, %88, %180, %285, %390, %495, %600, %705, %810, %915, %1020
  %129 = phi i8* [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %1020 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %915 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %810 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %705 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %600 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %495 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %390 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %285 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %180 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %88 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %1054 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %949 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %844 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %739 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %634 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %529 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %424 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %319 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %214 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %122 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %1057 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %952 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %847 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %742 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %637 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %532 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %427 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %322 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %217 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %125 ]
  call void @perror(i8* %129) #10
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  br label %144

130:                                              ; preds = %125
  call void @free(i8* %107) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %131 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %131, i8** %31, align 8, !tbaa !23
  %132 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %133 = bitcast i8* %131 to i8**
  store i8* %132, i8** %133, align 8, !tbaa !24
  %134 = getelementptr inbounds i8, i8* %131, i64 8
  %135 = bitcast i8* %134 to i64*
  store i64 4096, i64* %135, align 8, !tbaa !26
  %136 = call i64 @recvmsg(i32 %120, %struct.msghdr* nonnull %4, i32 0) #9
  %137 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %138 = getelementptr inbounds %struct.iovec, %struct.iovec* %137, i64 0, i32 0
  %139 = load i8*, i8** %138, align 8, !tbaa !24
  call void @free(i8* %139) #9
  %140 = call i32 @close(i32 %120) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %141 = add i32 %85, 16
  %142 = call i32 @sleep(i32 2) #9
  %143 = icmp slt i32 %141, 0
  br i1 %143, label %144, label %146

144:                                              ; preds = %82, %77, %130, %169, %174, %220, %274, %279, %325, %379, %384, %430, %484, %489, %535, %589, %594, %640, %694, %699, %745, %799, %804, %850, %904, %909, %955, %1009, %1014, %1060, %128
  %145 = call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([28 x i8], [28 x i8]* @str.14, i64 0, i64 0))
  br label %159

146:                                              ; preds = %130
  %147 = add nsw i32 %141, %42
  br label %151

148:                                              ; preds = %1003, %898, %793, %688, %583, %478, %373, %268, %163, %37
  %149 = phi i32 [ %41, %37 ], [ %167, %163 ], [ %272, %268 ], [ %377, %373 ], [ %482, %478 ], [ %587, %583 ], [ %692, %688 ], [ %797, %793 ], [ %902, %898 ], [ %1007, %1003 ]
  %150 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([29 x i8], [29 x i8]* @.str.4, i64 0, i64 0), i32 %149)
  br label %159

151:                                              ; preds = %75, %146
  %152 = phi i32 [ %147, %146 ], [ %76, %75 ]
  %153 = or i32 %33, 1
  %154 = icmp eq i32 %153, %21
  br i1 %154, label %155, label %160, !llvm.loop !27

155:                                              ; preds = %151, %261, %366, %471, %576, %681, %786, %891, %996, %1101, %19
  %156 = call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([25 x i8], [25 x i8]* @str, i64 0, i64 0))
  %157 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %158 = call i32 @close(i32 %157) #9
  br label %159

159:                                              ; preds = %32, %160, %265, %370, %475, %580, %685, %790, %895, %1000, %14, %10, %46, %57, %72, %144, %148, %17, %2, %155
  ret i32 -1

160:                                              ; preds = %151
  %161 = sub i32 %1, %152
  %162 = icmp ult i32 %161, 4
  br i1 %162, label %159, label %163

163:                                              ; preds = %160
  %164 = sext i32 %152 to i64
  %165 = getelementptr inbounds i8, i8* %0, i64 %164
  %166 = bitcast i8* %165 to i32*
  %167 = load i32, i32* %166, align 1
  %168 = add nsw i32 %152, 4
  switch i32 %167, label %148 [
    i32 0, label %236
    i32 1, label %169
  ]

169:                                              ; preds = %163
  %170 = sext i32 %168 to i64
  %171 = getelementptr inbounds i8, i8* %0, i64 %170
  %172 = sub i32 %1, %168
  %173 = icmp ult i32 %172, 16
  br i1 %173, label %144, label %174

174:                                              ; preds = %169
  %175 = getelementptr inbounds i8, i8* %171, i64 12
  %176 = bitcast i8* %175 to i32*
  %177 = load i32, i32* %176, align 1
  %178 = add i32 %172, -16
  %179 = icmp ult i32 %178, %177
  br i1 %179, label %144, label %180

180:                                              ; preds = %174
  %181 = getelementptr inbounds i8, i8* %171, i64 8
  %182 = bitcast i8* %181 to i32*
  %183 = load i32, i32* %182, align 1
  %184 = getelementptr inbounds i8, i8* %171, i64 4
  %185 = bitcast i8* %184 to i32*
  %186 = load i32, i32* %185, align 1
  %187 = bitcast i8* %171 to i32*
  %188 = load i32, i32* %187, align 1
  %189 = trunc i32 %188 to i16
  %190 = trunc i32 %186 to i16
  %191 = call i64 @time(i64* null) #9
  %192 = trunc i64 %191 to i32
  %193 = getelementptr inbounds i8, i8* %171, i64 16
  %194 = zext i32 %177 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %195 = and i32 %188, 65535
  %196 = and i32 %186, 65535
  %197 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %195, i32 %196, i32 %183, i32 %192, i64 %194) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %198 = add nuw nsw i64 %194, 16
  %199 = call noalias i8* @malloc(i64 %198) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %199, i8 0, i64 %198, i1 false) #9
  %200 = getelementptr inbounds i8, i8* %199, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %200, i8* nonnull align 1 %193, i64 %194, i1 false) #9
  %201 = trunc i64 %198 to i32
  %202 = bitcast i8* %199 to i32*
  store i32 %201, i32* %202, align 4, !tbaa !13
  %203 = getelementptr inbounds i8, i8* %199, i64 4
  %204 = bitcast i8* %203 to i16*
  store i16 %189, i16* %204, align 4, !tbaa !15
  %205 = getelementptr inbounds i8, i8* %199, i64 6
  %206 = bitcast i8* %205 to i16*
  store i16 %190, i16* %206, align 2, !tbaa !16
  %207 = getelementptr inbounds i8, i8* %199, i64 8
  %208 = bitcast i8* %207 to i32*
  store i32 %192, i32* %208, align 4, !tbaa !17
  %209 = call i32 @getpid() #9
  %210 = getelementptr inbounds i8, i8* %199, i64 12
  %211 = bitcast i8* %210 to i32*
  store i32 %209, i32* %211, align 4, !tbaa !18
  %212 = call i32 @socket(i32 16, i32 3, i32 %183) #9
  %213 = icmp slt i32 %212, 0
  br i1 %213, label %128, label %214

214:                                              ; preds = %180
  %215 = call i32 @bind(i32 %212, %struct.sockaddr* nonnull %28, i32 12) #9
  %216 = icmp slt i32 %215, 0
  br i1 %216, label %128, label %217

217:                                              ; preds = %214
  %218 = call i64 @sendto(i32 %212, i8* %199, i64 %198, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %219 = icmp slt i64 %218, 0
  br i1 %219, label %128, label %220

220:                                              ; preds = %217
  call void @free(i8* %199) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %221 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %221, i8** %31, align 8, !tbaa !23
  %222 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %223 = bitcast i8* %221 to i8**
  store i8* %222, i8** %223, align 8, !tbaa !24
  %224 = getelementptr inbounds i8, i8* %221, i64 8
  %225 = bitcast i8* %224 to i64*
  store i64 4096, i64* %225, align 8, !tbaa !26
  %226 = call i64 @recvmsg(i32 %212, %struct.msghdr* nonnull %4, i32 0) #9
  %227 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %228 = getelementptr inbounds %struct.iovec, %struct.iovec* %227, i64 0, i32 0
  %229 = load i8*, i8** %228, align 8, !tbaa !24
  call void @free(i8* %229) #9
  %230 = call i32 @close(i32 %212) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %231 = add i32 %177, 16
  %232 = call i32 @sleep(i32 2) #9
  %233 = icmp slt i32 %231, 0
  br i1 %233, label %144, label %234

234:                                              ; preds = %220
  %235 = add nsw i32 %231, %168
  br label %261

236:                                              ; preds = %163
  %237 = sub i32 %1, %168
  %238 = icmp ult i32 %237, 8
  br i1 %238, label %46, label %239

239:                                              ; preds = %236
  %240 = sext i32 %168 to i64
  %241 = getelementptr inbounds i8, i8* %0, i64 %240
  %242 = bitcast i8* %241 to i32*
  %243 = load i32, i32* %242, align 1
  %244 = add nsw i32 %152, 12
  %245 = sub i32 %1, %244
  %246 = icmp ult i32 %245, %243
  br i1 %246, label %57, label %247

247:                                              ; preds = %239
  %248 = getelementptr inbounds i8, i8* %241, i64 4
  %249 = bitcast i8* %248 to i32*
  %250 = load i32, i32* %249, align 1
  %251 = sext i32 %244 to i64
  %252 = getelementptr inbounds i8, i8* %0, i64 %251
  %253 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %250, i32 %243) #9
  %254 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %255 = zext i32 %243 to i64
  %256 = call i64 @sendto(i32 %254, i8* nonnull %252, i64 %255, i32 %250, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %257 = trunc i64 %256 to i32
  %258 = icmp slt i32 %257, 0
  br i1 %258, label %72, label %259

259:                                              ; preds = %247
  %260 = add i32 %243, %244
  br label %261

261:                                              ; preds = %259, %234
  %262 = phi i32 [ %235, %234 ], [ %260, %259 ]
  %263 = add nuw i32 %33, 2
  %264 = icmp eq i32 %263, %21
  br i1 %264, label %155, label %265, !llvm.loop !27

265:                                              ; preds = %261
  %266 = sub i32 %1, %262
  %267 = icmp ult i32 %266, 4
  br i1 %267, label %159, label %268

268:                                              ; preds = %265
  %269 = sext i32 %262 to i64
  %270 = getelementptr inbounds i8, i8* %0, i64 %269
  %271 = bitcast i8* %270 to i32*
  %272 = load i32, i32* %271, align 1
  %273 = add nsw i32 %262, 4
  switch i32 %272, label %148 [
    i32 0, label %341
    i32 1, label %274
  ]

274:                                              ; preds = %268
  %275 = sext i32 %273 to i64
  %276 = getelementptr inbounds i8, i8* %0, i64 %275
  %277 = sub i32 %1, %273
  %278 = icmp ult i32 %277, 16
  br i1 %278, label %144, label %279

279:                                              ; preds = %274
  %280 = getelementptr inbounds i8, i8* %276, i64 12
  %281 = bitcast i8* %280 to i32*
  %282 = load i32, i32* %281, align 1
  %283 = add i32 %277, -16
  %284 = icmp ult i32 %283, %282
  br i1 %284, label %144, label %285

285:                                              ; preds = %279
  %286 = getelementptr inbounds i8, i8* %276, i64 8
  %287 = bitcast i8* %286 to i32*
  %288 = load i32, i32* %287, align 1
  %289 = getelementptr inbounds i8, i8* %276, i64 4
  %290 = bitcast i8* %289 to i32*
  %291 = load i32, i32* %290, align 1
  %292 = bitcast i8* %276 to i32*
  %293 = load i32, i32* %292, align 1
  %294 = trunc i32 %293 to i16
  %295 = trunc i32 %291 to i16
  %296 = call i64 @time(i64* null) #9
  %297 = trunc i64 %296 to i32
  %298 = getelementptr inbounds i8, i8* %276, i64 16
  %299 = zext i32 %282 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %300 = and i32 %293, 65535
  %301 = and i32 %291, 65535
  %302 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %300, i32 %301, i32 %288, i32 %297, i64 %299) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %303 = add nuw nsw i64 %299, 16
  %304 = call noalias i8* @malloc(i64 %303) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %304, i8 0, i64 %303, i1 false) #9
  %305 = getelementptr inbounds i8, i8* %304, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %305, i8* nonnull align 1 %298, i64 %299, i1 false) #9
  %306 = trunc i64 %303 to i32
  %307 = bitcast i8* %304 to i32*
  store i32 %306, i32* %307, align 4, !tbaa !13
  %308 = getelementptr inbounds i8, i8* %304, i64 4
  %309 = bitcast i8* %308 to i16*
  store i16 %294, i16* %309, align 4, !tbaa !15
  %310 = getelementptr inbounds i8, i8* %304, i64 6
  %311 = bitcast i8* %310 to i16*
  store i16 %295, i16* %311, align 2, !tbaa !16
  %312 = getelementptr inbounds i8, i8* %304, i64 8
  %313 = bitcast i8* %312 to i32*
  store i32 %297, i32* %313, align 4, !tbaa !17
  %314 = call i32 @getpid() #9
  %315 = getelementptr inbounds i8, i8* %304, i64 12
  %316 = bitcast i8* %315 to i32*
  store i32 %314, i32* %316, align 4, !tbaa !18
  %317 = call i32 @socket(i32 16, i32 3, i32 %288) #9
  %318 = icmp slt i32 %317, 0
  br i1 %318, label %128, label %319

319:                                              ; preds = %285
  %320 = call i32 @bind(i32 %317, %struct.sockaddr* nonnull %28, i32 12) #9
  %321 = icmp slt i32 %320, 0
  br i1 %321, label %128, label %322

322:                                              ; preds = %319
  %323 = call i64 @sendto(i32 %317, i8* %304, i64 %303, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %324 = icmp slt i64 %323, 0
  br i1 %324, label %128, label %325

325:                                              ; preds = %322
  call void @free(i8* %304) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %326 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %326, i8** %31, align 8, !tbaa !23
  %327 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %328 = bitcast i8* %326 to i8**
  store i8* %327, i8** %328, align 8, !tbaa !24
  %329 = getelementptr inbounds i8, i8* %326, i64 8
  %330 = bitcast i8* %329 to i64*
  store i64 4096, i64* %330, align 8, !tbaa !26
  %331 = call i64 @recvmsg(i32 %317, %struct.msghdr* nonnull %4, i32 0) #9
  %332 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %333 = getelementptr inbounds %struct.iovec, %struct.iovec* %332, i64 0, i32 0
  %334 = load i8*, i8** %333, align 8, !tbaa !24
  call void @free(i8* %334) #9
  %335 = call i32 @close(i32 %317) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %336 = add i32 %282, 16
  %337 = call i32 @sleep(i32 2) #9
  %338 = icmp slt i32 %336, 0
  br i1 %338, label %144, label %339

339:                                              ; preds = %325
  %340 = add nsw i32 %336, %273
  br label %366

341:                                              ; preds = %268
  %342 = sub i32 %1, %273
  %343 = icmp ult i32 %342, 8
  br i1 %343, label %46, label %344

344:                                              ; preds = %341
  %345 = sext i32 %273 to i64
  %346 = getelementptr inbounds i8, i8* %0, i64 %345
  %347 = bitcast i8* %346 to i32*
  %348 = load i32, i32* %347, align 1
  %349 = add nsw i32 %262, 12
  %350 = sub i32 %1, %349
  %351 = icmp ult i32 %350, %348
  br i1 %351, label %57, label %352

352:                                              ; preds = %344
  %353 = getelementptr inbounds i8, i8* %346, i64 4
  %354 = bitcast i8* %353 to i32*
  %355 = load i32, i32* %354, align 1
  %356 = sext i32 %349 to i64
  %357 = getelementptr inbounds i8, i8* %0, i64 %356
  %358 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %355, i32 %348) #9
  %359 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %360 = zext i32 %348 to i64
  %361 = call i64 @sendto(i32 %359, i8* nonnull %357, i64 %360, i32 %355, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %362 = trunc i64 %361 to i32
  %363 = icmp slt i32 %362, 0
  br i1 %363, label %72, label %364

364:                                              ; preds = %352
  %365 = add i32 %348, %349
  br label %366

366:                                              ; preds = %364, %339
  %367 = phi i32 [ %340, %339 ], [ %365, %364 ]
  %368 = add nuw i32 %33, 3
  %369 = icmp eq i32 %368, %21
  br i1 %369, label %155, label %370, !llvm.loop !27

370:                                              ; preds = %366
  %371 = sub i32 %1, %367
  %372 = icmp ult i32 %371, 4
  br i1 %372, label %159, label %373

373:                                              ; preds = %370
  %374 = sext i32 %367 to i64
  %375 = getelementptr inbounds i8, i8* %0, i64 %374
  %376 = bitcast i8* %375 to i32*
  %377 = load i32, i32* %376, align 1
  %378 = add nsw i32 %367, 4
  switch i32 %377, label %148 [
    i32 0, label %446
    i32 1, label %379
  ]

379:                                              ; preds = %373
  %380 = sext i32 %378 to i64
  %381 = getelementptr inbounds i8, i8* %0, i64 %380
  %382 = sub i32 %1, %378
  %383 = icmp ult i32 %382, 16
  br i1 %383, label %144, label %384

384:                                              ; preds = %379
  %385 = getelementptr inbounds i8, i8* %381, i64 12
  %386 = bitcast i8* %385 to i32*
  %387 = load i32, i32* %386, align 1
  %388 = add i32 %382, -16
  %389 = icmp ult i32 %388, %387
  br i1 %389, label %144, label %390

390:                                              ; preds = %384
  %391 = getelementptr inbounds i8, i8* %381, i64 8
  %392 = bitcast i8* %391 to i32*
  %393 = load i32, i32* %392, align 1
  %394 = getelementptr inbounds i8, i8* %381, i64 4
  %395 = bitcast i8* %394 to i32*
  %396 = load i32, i32* %395, align 1
  %397 = bitcast i8* %381 to i32*
  %398 = load i32, i32* %397, align 1
  %399 = trunc i32 %398 to i16
  %400 = trunc i32 %396 to i16
  %401 = call i64 @time(i64* null) #9
  %402 = trunc i64 %401 to i32
  %403 = getelementptr inbounds i8, i8* %381, i64 16
  %404 = zext i32 %387 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %405 = and i32 %398, 65535
  %406 = and i32 %396, 65535
  %407 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %405, i32 %406, i32 %393, i32 %402, i64 %404) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %408 = add nuw nsw i64 %404, 16
  %409 = call noalias i8* @malloc(i64 %408) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %409, i8 0, i64 %408, i1 false) #9
  %410 = getelementptr inbounds i8, i8* %409, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %410, i8* nonnull align 1 %403, i64 %404, i1 false) #9
  %411 = trunc i64 %408 to i32
  %412 = bitcast i8* %409 to i32*
  store i32 %411, i32* %412, align 4, !tbaa !13
  %413 = getelementptr inbounds i8, i8* %409, i64 4
  %414 = bitcast i8* %413 to i16*
  store i16 %399, i16* %414, align 4, !tbaa !15
  %415 = getelementptr inbounds i8, i8* %409, i64 6
  %416 = bitcast i8* %415 to i16*
  store i16 %400, i16* %416, align 2, !tbaa !16
  %417 = getelementptr inbounds i8, i8* %409, i64 8
  %418 = bitcast i8* %417 to i32*
  store i32 %402, i32* %418, align 4, !tbaa !17
  %419 = call i32 @getpid() #9
  %420 = getelementptr inbounds i8, i8* %409, i64 12
  %421 = bitcast i8* %420 to i32*
  store i32 %419, i32* %421, align 4, !tbaa !18
  %422 = call i32 @socket(i32 16, i32 3, i32 %393) #9
  %423 = icmp slt i32 %422, 0
  br i1 %423, label %128, label %424

424:                                              ; preds = %390
  %425 = call i32 @bind(i32 %422, %struct.sockaddr* nonnull %28, i32 12) #9
  %426 = icmp slt i32 %425, 0
  br i1 %426, label %128, label %427

427:                                              ; preds = %424
  %428 = call i64 @sendto(i32 %422, i8* %409, i64 %408, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %429 = icmp slt i64 %428, 0
  br i1 %429, label %128, label %430

430:                                              ; preds = %427
  call void @free(i8* %409) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %431 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %431, i8** %31, align 8, !tbaa !23
  %432 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %433 = bitcast i8* %431 to i8**
  store i8* %432, i8** %433, align 8, !tbaa !24
  %434 = getelementptr inbounds i8, i8* %431, i64 8
  %435 = bitcast i8* %434 to i64*
  store i64 4096, i64* %435, align 8, !tbaa !26
  %436 = call i64 @recvmsg(i32 %422, %struct.msghdr* nonnull %4, i32 0) #9
  %437 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %438 = getelementptr inbounds %struct.iovec, %struct.iovec* %437, i64 0, i32 0
  %439 = load i8*, i8** %438, align 8, !tbaa !24
  call void @free(i8* %439) #9
  %440 = call i32 @close(i32 %422) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %441 = add i32 %387, 16
  %442 = call i32 @sleep(i32 2) #9
  %443 = icmp slt i32 %441, 0
  br i1 %443, label %144, label %444

444:                                              ; preds = %430
  %445 = add nsw i32 %441, %378
  br label %471

446:                                              ; preds = %373
  %447 = sub i32 %1, %378
  %448 = icmp ult i32 %447, 8
  br i1 %448, label %46, label %449

449:                                              ; preds = %446
  %450 = sext i32 %378 to i64
  %451 = getelementptr inbounds i8, i8* %0, i64 %450
  %452 = bitcast i8* %451 to i32*
  %453 = load i32, i32* %452, align 1
  %454 = add nsw i32 %367, 12
  %455 = sub i32 %1, %454
  %456 = icmp ult i32 %455, %453
  br i1 %456, label %57, label %457

457:                                              ; preds = %449
  %458 = getelementptr inbounds i8, i8* %451, i64 4
  %459 = bitcast i8* %458 to i32*
  %460 = load i32, i32* %459, align 1
  %461 = sext i32 %454 to i64
  %462 = getelementptr inbounds i8, i8* %0, i64 %461
  %463 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %460, i32 %453) #9
  %464 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %465 = zext i32 %453 to i64
  %466 = call i64 @sendto(i32 %464, i8* nonnull %462, i64 %465, i32 %460, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %467 = trunc i64 %466 to i32
  %468 = icmp slt i32 %467, 0
  br i1 %468, label %72, label %469

469:                                              ; preds = %457
  %470 = add i32 %453, %454
  br label %471

471:                                              ; preds = %469, %444
  %472 = phi i32 [ %445, %444 ], [ %470, %469 ]
  %473 = add nuw i32 %33, 4
  %474 = icmp eq i32 %473, %21
  br i1 %474, label %155, label %475, !llvm.loop !27

475:                                              ; preds = %471
  %476 = sub i32 %1, %472
  %477 = icmp ult i32 %476, 4
  br i1 %477, label %159, label %478

478:                                              ; preds = %475
  %479 = sext i32 %472 to i64
  %480 = getelementptr inbounds i8, i8* %0, i64 %479
  %481 = bitcast i8* %480 to i32*
  %482 = load i32, i32* %481, align 1
  %483 = add nsw i32 %472, 4
  switch i32 %482, label %148 [
    i32 0, label %551
    i32 1, label %484
  ]

484:                                              ; preds = %478
  %485 = sext i32 %483 to i64
  %486 = getelementptr inbounds i8, i8* %0, i64 %485
  %487 = sub i32 %1, %483
  %488 = icmp ult i32 %487, 16
  br i1 %488, label %144, label %489

489:                                              ; preds = %484
  %490 = getelementptr inbounds i8, i8* %486, i64 12
  %491 = bitcast i8* %490 to i32*
  %492 = load i32, i32* %491, align 1
  %493 = add i32 %487, -16
  %494 = icmp ult i32 %493, %492
  br i1 %494, label %144, label %495

495:                                              ; preds = %489
  %496 = getelementptr inbounds i8, i8* %486, i64 8
  %497 = bitcast i8* %496 to i32*
  %498 = load i32, i32* %497, align 1
  %499 = getelementptr inbounds i8, i8* %486, i64 4
  %500 = bitcast i8* %499 to i32*
  %501 = load i32, i32* %500, align 1
  %502 = bitcast i8* %486 to i32*
  %503 = load i32, i32* %502, align 1
  %504 = trunc i32 %503 to i16
  %505 = trunc i32 %501 to i16
  %506 = call i64 @time(i64* null) #9
  %507 = trunc i64 %506 to i32
  %508 = getelementptr inbounds i8, i8* %486, i64 16
  %509 = zext i32 %492 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %510 = and i32 %503, 65535
  %511 = and i32 %501, 65535
  %512 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %510, i32 %511, i32 %498, i32 %507, i64 %509) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %513 = add nuw nsw i64 %509, 16
  %514 = call noalias i8* @malloc(i64 %513) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %514, i8 0, i64 %513, i1 false) #9
  %515 = getelementptr inbounds i8, i8* %514, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %515, i8* nonnull align 1 %508, i64 %509, i1 false) #9
  %516 = trunc i64 %513 to i32
  %517 = bitcast i8* %514 to i32*
  store i32 %516, i32* %517, align 4, !tbaa !13
  %518 = getelementptr inbounds i8, i8* %514, i64 4
  %519 = bitcast i8* %518 to i16*
  store i16 %504, i16* %519, align 4, !tbaa !15
  %520 = getelementptr inbounds i8, i8* %514, i64 6
  %521 = bitcast i8* %520 to i16*
  store i16 %505, i16* %521, align 2, !tbaa !16
  %522 = getelementptr inbounds i8, i8* %514, i64 8
  %523 = bitcast i8* %522 to i32*
  store i32 %507, i32* %523, align 4, !tbaa !17
  %524 = call i32 @getpid() #9
  %525 = getelementptr inbounds i8, i8* %514, i64 12
  %526 = bitcast i8* %525 to i32*
  store i32 %524, i32* %526, align 4, !tbaa !18
  %527 = call i32 @socket(i32 16, i32 3, i32 %498) #9
  %528 = icmp slt i32 %527, 0
  br i1 %528, label %128, label %529

529:                                              ; preds = %495
  %530 = call i32 @bind(i32 %527, %struct.sockaddr* nonnull %28, i32 12) #9
  %531 = icmp slt i32 %530, 0
  br i1 %531, label %128, label %532

532:                                              ; preds = %529
  %533 = call i64 @sendto(i32 %527, i8* %514, i64 %513, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %534 = icmp slt i64 %533, 0
  br i1 %534, label %128, label %535

535:                                              ; preds = %532
  call void @free(i8* %514) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %536 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %536, i8** %31, align 8, !tbaa !23
  %537 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %538 = bitcast i8* %536 to i8**
  store i8* %537, i8** %538, align 8, !tbaa !24
  %539 = getelementptr inbounds i8, i8* %536, i64 8
  %540 = bitcast i8* %539 to i64*
  store i64 4096, i64* %540, align 8, !tbaa !26
  %541 = call i64 @recvmsg(i32 %527, %struct.msghdr* nonnull %4, i32 0) #9
  %542 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %543 = getelementptr inbounds %struct.iovec, %struct.iovec* %542, i64 0, i32 0
  %544 = load i8*, i8** %543, align 8, !tbaa !24
  call void @free(i8* %544) #9
  %545 = call i32 @close(i32 %527) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %546 = add i32 %492, 16
  %547 = call i32 @sleep(i32 2) #9
  %548 = icmp slt i32 %546, 0
  br i1 %548, label %144, label %549

549:                                              ; preds = %535
  %550 = add nsw i32 %546, %483
  br label %576

551:                                              ; preds = %478
  %552 = sub i32 %1, %483
  %553 = icmp ult i32 %552, 8
  br i1 %553, label %46, label %554

554:                                              ; preds = %551
  %555 = sext i32 %483 to i64
  %556 = getelementptr inbounds i8, i8* %0, i64 %555
  %557 = bitcast i8* %556 to i32*
  %558 = load i32, i32* %557, align 1
  %559 = add nsw i32 %472, 12
  %560 = sub i32 %1, %559
  %561 = icmp ult i32 %560, %558
  br i1 %561, label %57, label %562

562:                                              ; preds = %554
  %563 = getelementptr inbounds i8, i8* %556, i64 4
  %564 = bitcast i8* %563 to i32*
  %565 = load i32, i32* %564, align 1
  %566 = sext i32 %559 to i64
  %567 = getelementptr inbounds i8, i8* %0, i64 %566
  %568 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %565, i32 %558) #9
  %569 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %570 = zext i32 %558 to i64
  %571 = call i64 @sendto(i32 %569, i8* nonnull %567, i64 %570, i32 %565, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %572 = trunc i64 %571 to i32
  %573 = icmp slt i32 %572, 0
  br i1 %573, label %72, label %574

574:                                              ; preds = %562
  %575 = add i32 %558, %559
  br label %576

576:                                              ; preds = %574, %549
  %577 = phi i32 [ %550, %549 ], [ %575, %574 ]
  %578 = add nuw i32 %33, 5
  %579 = icmp eq i32 %578, %21
  br i1 %579, label %155, label %580, !llvm.loop !27

580:                                              ; preds = %576
  %581 = sub i32 %1, %577
  %582 = icmp ult i32 %581, 4
  br i1 %582, label %159, label %583

583:                                              ; preds = %580
  %584 = sext i32 %577 to i64
  %585 = getelementptr inbounds i8, i8* %0, i64 %584
  %586 = bitcast i8* %585 to i32*
  %587 = load i32, i32* %586, align 1
  %588 = add nsw i32 %577, 4
  switch i32 %587, label %148 [
    i32 0, label %656
    i32 1, label %589
  ]

589:                                              ; preds = %583
  %590 = sext i32 %588 to i64
  %591 = getelementptr inbounds i8, i8* %0, i64 %590
  %592 = sub i32 %1, %588
  %593 = icmp ult i32 %592, 16
  br i1 %593, label %144, label %594

594:                                              ; preds = %589
  %595 = getelementptr inbounds i8, i8* %591, i64 12
  %596 = bitcast i8* %595 to i32*
  %597 = load i32, i32* %596, align 1
  %598 = add i32 %592, -16
  %599 = icmp ult i32 %598, %597
  br i1 %599, label %144, label %600

600:                                              ; preds = %594
  %601 = getelementptr inbounds i8, i8* %591, i64 8
  %602 = bitcast i8* %601 to i32*
  %603 = load i32, i32* %602, align 1
  %604 = getelementptr inbounds i8, i8* %591, i64 4
  %605 = bitcast i8* %604 to i32*
  %606 = load i32, i32* %605, align 1
  %607 = bitcast i8* %591 to i32*
  %608 = load i32, i32* %607, align 1
  %609 = trunc i32 %608 to i16
  %610 = trunc i32 %606 to i16
  %611 = call i64 @time(i64* null) #9
  %612 = trunc i64 %611 to i32
  %613 = getelementptr inbounds i8, i8* %591, i64 16
  %614 = zext i32 %597 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %615 = and i32 %608, 65535
  %616 = and i32 %606, 65535
  %617 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %615, i32 %616, i32 %603, i32 %612, i64 %614) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %618 = add nuw nsw i64 %614, 16
  %619 = call noalias i8* @malloc(i64 %618) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %619, i8 0, i64 %618, i1 false) #9
  %620 = getelementptr inbounds i8, i8* %619, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %620, i8* nonnull align 1 %613, i64 %614, i1 false) #9
  %621 = trunc i64 %618 to i32
  %622 = bitcast i8* %619 to i32*
  store i32 %621, i32* %622, align 4, !tbaa !13
  %623 = getelementptr inbounds i8, i8* %619, i64 4
  %624 = bitcast i8* %623 to i16*
  store i16 %609, i16* %624, align 4, !tbaa !15
  %625 = getelementptr inbounds i8, i8* %619, i64 6
  %626 = bitcast i8* %625 to i16*
  store i16 %610, i16* %626, align 2, !tbaa !16
  %627 = getelementptr inbounds i8, i8* %619, i64 8
  %628 = bitcast i8* %627 to i32*
  store i32 %612, i32* %628, align 4, !tbaa !17
  %629 = call i32 @getpid() #9
  %630 = getelementptr inbounds i8, i8* %619, i64 12
  %631 = bitcast i8* %630 to i32*
  store i32 %629, i32* %631, align 4, !tbaa !18
  %632 = call i32 @socket(i32 16, i32 3, i32 %603) #9
  %633 = icmp slt i32 %632, 0
  br i1 %633, label %128, label %634

634:                                              ; preds = %600
  %635 = call i32 @bind(i32 %632, %struct.sockaddr* nonnull %28, i32 12) #9
  %636 = icmp slt i32 %635, 0
  br i1 %636, label %128, label %637

637:                                              ; preds = %634
  %638 = call i64 @sendto(i32 %632, i8* %619, i64 %618, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %639 = icmp slt i64 %638, 0
  br i1 %639, label %128, label %640

640:                                              ; preds = %637
  call void @free(i8* %619) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %641 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %641, i8** %31, align 8, !tbaa !23
  %642 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %643 = bitcast i8* %641 to i8**
  store i8* %642, i8** %643, align 8, !tbaa !24
  %644 = getelementptr inbounds i8, i8* %641, i64 8
  %645 = bitcast i8* %644 to i64*
  store i64 4096, i64* %645, align 8, !tbaa !26
  %646 = call i64 @recvmsg(i32 %632, %struct.msghdr* nonnull %4, i32 0) #9
  %647 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %648 = getelementptr inbounds %struct.iovec, %struct.iovec* %647, i64 0, i32 0
  %649 = load i8*, i8** %648, align 8, !tbaa !24
  call void @free(i8* %649) #9
  %650 = call i32 @close(i32 %632) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %651 = add i32 %597, 16
  %652 = call i32 @sleep(i32 2) #9
  %653 = icmp slt i32 %651, 0
  br i1 %653, label %144, label %654

654:                                              ; preds = %640
  %655 = add nsw i32 %651, %588
  br label %681

656:                                              ; preds = %583
  %657 = sub i32 %1, %588
  %658 = icmp ult i32 %657, 8
  br i1 %658, label %46, label %659

659:                                              ; preds = %656
  %660 = sext i32 %588 to i64
  %661 = getelementptr inbounds i8, i8* %0, i64 %660
  %662 = bitcast i8* %661 to i32*
  %663 = load i32, i32* %662, align 1
  %664 = add nsw i32 %577, 12
  %665 = sub i32 %1, %664
  %666 = icmp ult i32 %665, %663
  br i1 %666, label %57, label %667

667:                                              ; preds = %659
  %668 = getelementptr inbounds i8, i8* %661, i64 4
  %669 = bitcast i8* %668 to i32*
  %670 = load i32, i32* %669, align 1
  %671 = sext i32 %664 to i64
  %672 = getelementptr inbounds i8, i8* %0, i64 %671
  %673 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %670, i32 %663) #9
  %674 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %675 = zext i32 %663 to i64
  %676 = call i64 @sendto(i32 %674, i8* nonnull %672, i64 %675, i32 %670, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %677 = trunc i64 %676 to i32
  %678 = icmp slt i32 %677, 0
  br i1 %678, label %72, label %679

679:                                              ; preds = %667
  %680 = add i32 %663, %664
  br label %681

681:                                              ; preds = %679, %654
  %682 = phi i32 [ %655, %654 ], [ %680, %679 ]
  %683 = add nuw i32 %33, 6
  %684 = icmp eq i32 %683, %21
  br i1 %684, label %155, label %685, !llvm.loop !27

685:                                              ; preds = %681
  %686 = sub i32 %1, %682
  %687 = icmp ult i32 %686, 4
  br i1 %687, label %159, label %688

688:                                              ; preds = %685
  %689 = sext i32 %682 to i64
  %690 = getelementptr inbounds i8, i8* %0, i64 %689
  %691 = bitcast i8* %690 to i32*
  %692 = load i32, i32* %691, align 1
  %693 = add nsw i32 %682, 4
  switch i32 %692, label %148 [
    i32 0, label %761
    i32 1, label %694
  ]

694:                                              ; preds = %688
  %695 = sext i32 %693 to i64
  %696 = getelementptr inbounds i8, i8* %0, i64 %695
  %697 = sub i32 %1, %693
  %698 = icmp ult i32 %697, 16
  br i1 %698, label %144, label %699

699:                                              ; preds = %694
  %700 = getelementptr inbounds i8, i8* %696, i64 12
  %701 = bitcast i8* %700 to i32*
  %702 = load i32, i32* %701, align 1
  %703 = add i32 %697, -16
  %704 = icmp ult i32 %703, %702
  br i1 %704, label %144, label %705

705:                                              ; preds = %699
  %706 = getelementptr inbounds i8, i8* %696, i64 8
  %707 = bitcast i8* %706 to i32*
  %708 = load i32, i32* %707, align 1
  %709 = getelementptr inbounds i8, i8* %696, i64 4
  %710 = bitcast i8* %709 to i32*
  %711 = load i32, i32* %710, align 1
  %712 = bitcast i8* %696 to i32*
  %713 = load i32, i32* %712, align 1
  %714 = trunc i32 %713 to i16
  %715 = trunc i32 %711 to i16
  %716 = call i64 @time(i64* null) #9
  %717 = trunc i64 %716 to i32
  %718 = getelementptr inbounds i8, i8* %696, i64 16
  %719 = zext i32 %702 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %720 = and i32 %713, 65535
  %721 = and i32 %711, 65535
  %722 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %720, i32 %721, i32 %708, i32 %717, i64 %719) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %723 = add nuw nsw i64 %719, 16
  %724 = call noalias i8* @malloc(i64 %723) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %724, i8 0, i64 %723, i1 false) #9
  %725 = getelementptr inbounds i8, i8* %724, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %725, i8* nonnull align 1 %718, i64 %719, i1 false) #9
  %726 = trunc i64 %723 to i32
  %727 = bitcast i8* %724 to i32*
  store i32 %726, i32* %727, align 4, !tbaa !13
  %728 = getelementptr inbounds i8, i8* %724, i64 4
  %729 = bitcast i8* %728 to i16*
  store i16 %714, i16* %729, align 4, !tbaa !15
  %730 = getelementptr inbounds i8, i8* %724, i64 6
  %731 = bitcast i8* %730 to i16*
  store i16 %715, i16* %731, align 2, !tbaa !16
  %732 = getelementptr inbounds i8, i8* %724, i64 8
  %733 = bitcast i8* %732 to i32*
  store i32 %717, i32* %733, align 4, !tbaa !17
  %734 = call i32 @getpid() #9
  %735 = getelementptr inbounds i8, i8* %724, i64 12
  %736 = bitcast i8* %735 to i32*
  store i32 %734, i32* %736, align 4, !tbaa !18
  %737 = call i32 @socket(i32 16, i32 3, i32 %708) #9
  %738 = icmp slt i32 %737, 0
  br i1 %738, label %128, label %739

739:                                              ; preds = %705
  %740 = call i32 @bind(i32 %737, %struct.sockaddr* nonnull %28, i32 12) #9
  %741 = icmp slt i32 %740, 0
  br i1 %741, label %128, label %742

742:                                              ; preds = %739
  %743 = call i64 @sendto(i32 %737, i8* %724, i64 %723, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %744 = icmp slt i64 %743, 0
  br i1 %744, label %128, label %745

745:                                              ; preds = %742
  call void @free(i8* %724) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %746 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %746, i8** %31, align 8, !tbaa !23
  %747 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %748 = bitcast i8* %746 to i8**
  store i8* %747, i8** %748, align 8, !tbaa !24
  %749 = getelementptr inbounds i8, i8* %746, i64 8
  %750 = bitcast i8* %749 to i64*
  store i64 4096, i64* %750, align 8, !tbaa !26
  %751 = call i64 @recvmsg(i32 %737, %struct.msghdr* nonnull %4, i32 0) #9
  %752 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %753 = getelementptr inbounds %struct.iovec, %struct.iovec* %752, i64 0, i32 0
  %754 = load i8*, i8** %753, align 8, !tbaa !24
  call void @free(i8* %754) #9
  %755 = call i32 @close(i32 %737) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %756 = add i32 %702, 16
  %757 = call i32 @sleep(i32 2) #9
  %758 = icmp slt i32 %756, 0
  br i1 %758, label %144, label %759

759:                                              ; preds = %745
  %760 = add nsw i32 %756, %693
  br label %786

761:                                              ; preds = %688
  %762 = sub i32 %1, %693
  %763 = icmp ult i32 %762, 8
  br i1 %763, label %46, label %764

764:                                              ; preds = %761
  %765 = sext i32 %693 to i64
  %766 = getelementptr inbounds i8, i8* %0, i64 %765
  %767 = bitcast i8* %766 to i32*
  %768 = load i32, i32* %767, align 1
  %769 = add nsw i32 %682, 12
  %770 = sub i32 %1, %769
  %771 = icmp ult i32 %770, %768
  br i1 %771, label %57, label %772

772:                                              ; preds = %764
  %773 = getelementptr inbounds i8, i8* %766, i64 4
  %774 = bitcast i8* %773 to i32*
  %775 = load i32, i32* %774, align 1
  %776 = sext i32 %769 to i64
  %777 = getelementptr inbounds i8, i8* %0, i64 %776
  %778 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %775, i32 %768) #9
  %779 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %780 = zext i32 %768 to i64
  %781 = call i64 @sendto(i32 %779, i8* nonnull %777, i64 %780, i32 %775, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %782 = trunc i64 %781 to i32
  %783 = icmp slt i32 %782, 0
  br i1 %783, label %72, label %784

784:                                              ; preds = %772
  %785 = add i32 %768, %769
  br label %786

786:                                              ; preds = %784, %759
  %787 = phi i32 [ %760, %759 ], [ %785, %784 ]
  %788 = add nuw i32 %33, 7
  %789 = icmp eq i32 %788, %21
  br i1 %789, label %155, label %790, !llvm.loop !27

790:                                              ; preds = %786
  %791 = sub i32 %1, %787
  %792 = icmp ult i32 %791, 4
  br i1 %792, label %159, label %793

793:                                              ; preds = %790
  %794 = sext i32 %787 to i64
  %795 = getelementptr inbounds i8, i8* %0, i64 %794
  %796 = bitcast i8* %795 to i32*
  %797 = load i32, i32* %796, align 1
  %798 = add nsw i32 %787, 4
  switch i32 %797, label %148 [
    i32 0, label %866
    i32 1, label %799
  ]

799:                                              ; preds = %793
  %800 = sext i32 %798 to i64
  %801 = getelementptr inbounds i8, i8* %0, i64 %800
  %802 = sub i32 %1, %798
  %803 = icmp ult i32 %802, 16
  br i1 %803, label %144, label %804

804:                                              ; preds = %799
  %805 = getelementptr inbounds i8, i8* %801, i64 12
  %806 = bitcast i8* %805 to i32*
  %807 = load i32, i32* %806, align 1
  %808 = add i32 %802, -16
  %809 = icmp ult i32 %808, %807
  br i1 %809, label %144, label %810

810:                                              ; preds = %804
  %811 = getelementptr inbounds i8, i8* %801, i64 8
  %812 = bitcast i8* %811 to i32*
  %813 = load i32, i32* %812, align 1
  %814 = getelementptr inbounds i8, i8* %801, i64 4
  %815 = bitcast i8* %814 to i32*
  %816 = load i32, i32* %815, align 1
  %817 = bitcast i8* %801 to i32*
  %818 = load i32, i32* %817, align 1
  %819 = trunc i32 %818 to i16
  %820 = trunc i32 %816 to i16
  %821 = call i64 @time(i64* null) #9
  %822 = trunc i64 %821 to i32
  %823 = getelementptr inbounds i8, i8* %801, i64 16
  %824 = zext i32 %807 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %825 = and i32 %818, 65535
  %826 = and i32 %816, 65535
  %827 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %825, i32 %826, i32 %813, i32 %822, i64 %824) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %828 = add nuw nsw i64 %824, 16
  %829 = call noalias i8* @malloc(i64 %828) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %829, i8 0, i64 %828, i1 false) #9
  %830 = getelementptr inbounds i8, i8* %829, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %830, i8* nonnull align 1 %823, i64 %824, i1 false) #9
  %831 = trunc i64 %828 to i32
  %832 = bitcast i8* %829 to i32*
  store i32 %831, i32* %832, align 4, !tbaa !13
  %833 = getelementptr inbounds i8, i8* %829, i64 4
  %834 = bitcast i8* %833 to i16*
  store i16 %819, i16* %834, align 4, !tbaa !15
  %835 = getelementptr inbounds i8, i8* %829, i64 6
  %836 = bitcast i8* %835 to i16*
  store i16 %820, i16* %836, align 2, !tbaa !16
  %837 = getelementptr inbounds i8, i8* %829, i64 8
  %838 = bitcast i8* %837 to i32*
  store i32 %822, i32* %838, align 4, !tbaa !17
  %839 = call i32 @getpid() #9
  %840 = getelementptr inbounds i8, i8* %829, i64 12
  %841 = bitcast i8* %840 to i32*
  store i32 %839, i32* %841, align 4, !tbaa !18
  %842 = call i32 @socket(i32 16, i32 3, i32 %813) #9
  %843 = icmp slt i32 %842, 0
  br i1 %843, label %128, label %844

844:                                              ; preds = %810
  %845 = call i32 @bind(i32 %842, %struct.sockaddr* nonnull %28, i32 12) #9
  %846 = icmp slt i32 %845, 0
  br i1 %846, label %128, label %847

847:                                              ; preds = %844
  %848 = call i64 @sendto(i32 %842, i8* %829, i64 %828, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %849 = icmp slt i64 %848, 0
  br i1 %849, label %128, label %850

850:                                              ; preds = %847
  call void @free(i8* %829) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %851 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %851, i8** %31, align 8, !tbaa !23
  %852 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %853 = bitcast i8* %851 to i8**
  store i8* %852, i8** %853, align 8, !tbaa !24
  %854 = getelementptr inbounds i8, i8* %851, i64 8
  %855 = bitcast i8* %854 to i64*
  store i64 4096, i64* %855, align 8, !tbaa !26
  %856 = call i64 @recvmsg(i32 %842, %struct.msghdr* nonnull %4, i32 0) #9
  %857 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %858 = getelementptr inbounds %struct.iovec, %struct.iovec* %857, i64 0, i32 0
  %859 = load i8*, i8** %858, align 8, !tbaa !24
  call void @free(i8* %859) #9
  %860 = call i32 @close(i32 %842) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %861 = add i32 %807, 16
  %862 = call i32 @sleep(i32 2) #9
  %863 = icmp slt i32 %861, 0
  br i1 %863, label %144, label %864

864:                                              ; preds = %850
  %865 = add nsw i32 %861, %798
  br label %891

866:                                              ; preds = %793
  %867 = sub i32 %1, %798
  %868 = icmp ult i32 %867, 8
  br i1 %868, label %46, label %869

869:                                              ; preds = %866
  %870 = sext i32 %798 to i64
  %871 = getelementptr inbounds i8, i8* %0, i64 %870
  %872 = bitcast i8* %871 to i32*
  %873 = load i32, i32* %872, align 1
  %874 = add nsw i32 %787, 12
  %875 = sub i32 %1, %874
  %876 = icmp ult i32 %875, %873
  br i1 %876, label %57, label %877

877:                                              ; preds = %869
  %878 = getelementptr inbounds i8, i8* %871, i64 4
  %879 = bitcast i8* %878 to i32*
  %880 = load i32, i32* %879, align 1
  %881 = sext i32 %874 to i64
  %882 = getelementptr inbounds i8, i8* %0, i64 %881
  %883 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %880, i32 %873) #9
  %884 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %885 = zext i32 %873 to i64
  %886 = call i64 @sendto(i32 %884, i8* nonnull %882, i64 %885, i32 %880, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %887 = trunc i64 %886 to i32
  %888 = icmp slt i32 %887, 0
  br i1 %888, label %72, label %889

889:                                              ; preds = %877
  %890 = add i32 %873, %874
  br label %891

891:                                              ; preds = %889, %864
  %892 = phi i32 [ %865, %864 ], [ %890, %889 ]
  %893 = add nuw i32 %33, 8
  %894 = icmp eq i32 %893, %21
  br i1 %894, label %155, label %895, !llvm.loop !27

895:                                              ; preds = %891
  %896 = sub i32 %1, %892
  %897 = icmp ult i32 %896, 4
  br i1 %897, label %159, label %898

898:                                              ; preds = %895
  %899 = sext i32 %892 to i64
  %900 = getelementptr inbounds i8, i8* %0, i64 %899
  %901 = bitcast i8* %900 to i32*
  %902 = load i32, i32* %901, align 1
  %903 = add nsw i32 %892, 4
  switch i32 %902, label %148 [
    i32 0, label %971
    i32 1, label %904
  ]

904:                                              ; preds = %898
  %905 = sext i32 %903 to i64
  %906 = getelementptr inbounds i8, i8* %0, i64 %905
  %907 = sub i32 %1, %903
  %908 = icmp ult i32 %907, 16
  br i1 %908, label %144, label %909

909:                                              ; preds = %904
  %910 = getelementptr inbounds i8, i8* %906, i64 12
  %911 = bitcast i8* %910 to i32*
  %912 = load i32, i32* %911, align 1
  %913 = add i32 %907, -16
  %914 = icmp ult i32 %913, %912
  br i1 %914, label %144, label %915

915:                                              ; preds = %909
  %916 = getelementptr inbounds i8, i8* %906, i64 8
  %917 = bitcast i8* %916 to i32*
  %918 = load i32, i32* %917, align 1
  %919 = getelementptr inbounds i8, i8* %906, i64 4
  %920 = bitcast i8* %919 to i32*
  %921 = load i32, i32* %920, align 1
  %922 = bitcast i8* %906 to i32*
  %923 = load i32, i32* %922, align 1
  %924 = trunc i32 %923 to i16
  %925 = trunc i32 %921 to i16
  %926 = call i64 @time(i64* null) #9
  %927 = trunc i64 %926 to i32
  %928 = getelementptr inbounds i8, i8* %906, i64 16
  %929 = zext i32 %912 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %930 = and i32 %923, 65535
  %931 = and i32 %921, 65535
  %932 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %930, i32 %931, i32 %918, i32 %927, i64 %929) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %933 = add nuw nsw i64 %929, 16
  %934 = call noalias i8* @malloc(i64 %933) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %934, i8 0, i64 %933, i1 false) #9
  %935 = getelementptr inbounds i8, i8* %934, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %935, i8* nonnull align 1 %928, i64 %929, i1 false) #9
  %936 = trunc i64 %933 to i32
  %937 = bitcast i8* %934 to i32*
  store i32 %936, i32* %937, align 4, !tbaa !13
  %938 = getelementptr inbounds i8, i8* %934, i64 4
  %939 = bitcast i8* %938 to i16*
  store i16 %924, i16* %939, align 4, !tbaa !15
  %940 = getelementptr inbounds i8, i8* %934, i64 6
  %941 = bitcast i8* %940 to i16*
  store i16 %925, i16* %941, align 2, !tbaa !16
  %942 = getelementptr inbounds i8, i8* %934, i64 8
  %943 = bitcast i8* %942 to i32*
  store i32 %927, i32* %943, align 4, !tbaa !17
  %944 = call i32 @getpid() #9
  %945 = getelementptr inbounds i8, i8* %934, i64 12
  %946 = bitcast i8* %945 to i32*
  store i32 %944, i32* %946, align 4, !tbaa !18
  %947 = call i32 @socket(i32 16, i32 3, i32 %918) #9
  %948 = icmp slt i32 %947, 0
  br i1 %948, label %128, label %949

949:                                              ; preds = %915
  %950 = call i32 @bind(i32 %947, %struct.sockaddr* nonnull %28, i32 12) #9
  %951 = icmp slt i32 %950, 0
  br i1 %951, label %128, label %952

952:                                              ; preds = %949
  %953 = call i64 @sendto(i32 %947, i8* %934, i64 %933, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %954 = icmp slt i64 %953, 0
  br i1 %954, label %128, label %955

955:                                              ; preds = %952
  call void @free(i8* %934) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %956 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %956, i8** %31, align 8, !tbaa !23
  %957 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %958 = bitcast i8* %956 to i8**
  store i8* %957, i8** %958, align 8, !tbaa !24
  %959 = getelementptr inbounds i8, i8* %956, i64 8
  %960 = bitcast i8* %959 to i64*
  store i64 4096, i64* %960, align 8, !tbaa !26
  %961 = call i64 @recvmsg(i32 %947, %struct.msghdr* nonnull %4, i32 0) #9
  %962 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %963 = getelementptr inbounds %struct.iovec, %struct.iovec* %962, i64 0, i32 0
  %964 = load i8*, i8** %963, align 8, !tbaa !24
  call void @free(i8* %964) #9
  %965 = call i32 @close(i32 %947) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %966 = add i32 %912, 16
  %967 = call i32 @sleep(i32 2) #9
  %968 = icmp slt i32 %966, 0
  br i1 %968, label %144, label %969

969:                                              ; preds = %955
  %970 = add nsw i32 %966, %903
  br label %996

971:                                              ; preds = %898
  %972 = sub i32 %1, %903
  %973 = icmp ult i32 %972, 8
  br i1 %973, label %46, label %974

974:                                              ; preds = %971
  %975 = sext i32 %903 to i64
  %976 = getelementptr inbounds i8, i8* %0, i64 %975
  %977 = bitcast i8* %976 to i32*
  %978 = load i32, i32* %977, align 1
  %979 = add nsw i32 %892, 12
  %980 = sub i32 %1, %979
  %981 = icmp ult i32 %980, %978
  br i1 %981, label %57, label %982

982:                                              ; preds = %974
  %983 = getelementptr inbounds i8, i8* %976, i64 4
  %984 = bitcast i8* %983 to i32*
  %985 = load i32, i32* %984, align 1
  %986 = sext i32 %979 to i64
  %987 = getelementptr inbounds i8, i8* %0, i64 %986
  %988 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %985, i32 %978) #9
  %989 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %990 = zext i32 %978 to i64
  %991 = call i64 @sendto(i32 %989, i8* nonnull %987, i64 %990, i32 %985, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %992 = trunc i64 %991 to i32
  %993 = icmp slt i32 %992, 0
  br i1 %993, label %72, label %994

994:                                              ; preds = %982
  %995 = add i32 %978, %979
  br label %996

996:                                              ; preds = %994, %969
  %997 = phi i32 [ %970, %969 ], [ %995, %994 ]
  %998 = add nuw i32 %33, 9
  %999 = icmp eq i32 %998, %21
  br i1 %999, label %155, label %1000, !llvm.loop !27

1000:                                             ; preds = %996
  %1001 = sub i32 %1, %997
  %1002 = icmp ult i32 %1001, 4
  br i1 %1002, label %159, label %1003

1003:                                             ; preds = %1000
  %1004 = sext i32 %997 to i64
  %1005 = getelementptr inbounds i8, i8* %0, i64 %1004
  %1006 = bitcast i8* %1005 to i32*
  %1007 = load i32, i32* %1006, align 1
  %1008 = add nsw i32 %997, 4
  switch i32 %1007, label %148 [
    i32 0, label %1076
    i32 1, label %1009
  ]

1009:                                             ; preds = %1003
  %1010 = sext i32 %1008 to i64
  %1011 = getelementptr inbounds i8, i8* %0, i64 %1010
  %1012 = sub i32 %1, %1008
  %1013 = icmp ult i32 %1012, 16
  br i1 %1013, label %144, label %1014

1014:                                             ; preds = %1009
  %1015 = getelementptr inbounds i8, i8* %1011, i64 12
  %1016 = bitcast i8* %1015 to i32*
  %1017 = load i32, i32* %1016, align 1
  %1018 = add i32 %1012, -16
  %1019 = icmp ult i32 %1018, %1017
  br i1 %1019, label %144, label %1020

1020:                                             ; preds = %1014
  %1021 = getelementptr inbounds i8, i8* %1011, i64 8
  %1022 = bitcast i8* %1021 to i32*
  %1023 = load i32, i32* %1022, align 1
  %1024 = getelementptr inbounds i8, i8* %1011, i64 4
  %1025 = bitcast i8* %1024 to i32*
  %1026 = load i32, i32* %1025, align 1
  %1027 = bitcast i8* %1011 to i32*
  %1028 = load i32, i32* %1027, align 1
  %1029 = trunc i32 %1028 to i16
  %1030 = trunc i32 %1026 to i16
  %1031 = call i64 @time(i64* null) #9
  %1032 = trunc i64 %1031 to i32
  %1033 = getelementptr inbounds i8, i8* %1011, i64 16
  %1034 = zext i32 %1017 to i64
  call void @llvm.lifetime.start.p0i8(i64 12, i8* nonnull %25) #9
  call void @llvm.lifetime.start.p0i8(i64 56, i8* nonnull %26) #9
  %1035 = and i32 %1028, 65535
  %1036 = and i32 %1026, 65535
  %1037 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([71 x i8], [71 x i8]* @.str.10, i64 0, i64 0), i32 %1035, i32 %1036, i32 %1023, i32 %1032, i64 %1034) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 8 dereferenceable(56) %26, i8 0, i64 56, i1 false) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 4 dereferenceable(12) %25, i8 0, i64 12, i1 false) #9
  store i16 16, i16* %27, align 4, !tbaa !11
  %1038 = add nuw nsw i64 %1034, 16
  %1039 = call noalias i8* @malloc(i64 %1038) #9
  call void @llvm.memset.p0i8.i64(i8* nonnull align 1 dereferenceable(1) %1039, i8 0, i64 %1038, i1 false) #9
  %1040 = getelementptr inbounds i8, i8* %1039, i64 16
  call void @llvm.memcpy.p0i8.p0i8.i64(i8* nonnull align 1 %1040, i8* nonnull align 1 %1033, i64 %1034, i1 false) #9
  %1041 = trunc i64 %1038 to i32
  %1042 = bitcast i8* %1039 to i32*
  store i32 %1041, i32* %1042, align 4, !tbaa !13
  %1043 = getelementptr inbounds i8, i8* %1039, i64 4
  %1044 = bitcast i8* %1043 to i16*
  store i16 %1029, i16* %1044, align 4, !tbaa !15
  %1045 = getelementptr inbounds i8, i8* %1039, i64 6
  %1046 = bitcast i8* %1045 to i16*
  store i16 %1030, i16* %1046, align 2, !tbaa !16
  %1047 = getelementptr inbounds i8, i8* %1039, i64 8
  %1048 = bitcast i8* %1047 to i32*
  store i32 %1032, i32* %1048, align 4, !tbaa !17
  %1049 = call i32 @getpid() #9
  %1050 = getelementptr inbounds i8, i8* %1039, i64 12
  %1051 = bitcast i8* %1050 to i32*
  store i32 %1049, i32* %1051, align 4, !tbaa !18
  %1052 = call i32 @socket(i32 16, i32 3, i32 %1023) #9
  %1053 = icmp slt i32 %1052, 0
  br i1 %1053, label %128, label %1054

1054:                                             ; preds = %1020
  %1055 = call i32 @bind(i32 %1052, %struct.sockaddr* nonnull %28, i32 12) #9
  %1056 = icmp slt i32 %1055, 0
  br i1 %1056, label %128, label %1057

1057:                                             ; preds = %1054
  %1058 = call i64 @sendto(i32 %1052, i8* %1039, i64 %1038, i32 0, %struct.sockaddr* nonnull %28, i32 12) #9
  %1059 = icmp slt i64 %1058, 0
  br i1 %1059, label %128, label %1060

1060:                                             ; preds = %1057
  call void @free(i8* %1039) #9
  store i64 1, i64* %29, align 8, !tbaa !19
  %1061 = call noalias dereferenceable_or_null(16) i8* @malloc(i64 16) #9
  store i8* %1061, i8** %31, align 8, !tbaa !23
  %1062 = call noalias dereferenceable_or_null(4096) i8* @malloc(i64 4096) #9
  %1063 = bitcast i8* %1061 to i8**
  store i8* %1062, i8** %1063, align 8, !tbaa !24
  %1064 = getelementptr inbounds i8, i8* %1061, i64 8
  %1065 = bitcast i8* %1064 to i64*
  store i64 4096, i64* %1065, align 8, !tbaa !26
  %1066 = call i64 @recvmsg(i32 %1052, %struct.msghdr* nonnull %4, i32 0) #9
  %1067 = load %struct.iovec*, %struct.iovec** %30, align 8, !tbaa !23
  %1068 = getelementptr inbounds %struct.iovec, %struct.iovec* %1067, i64 0, i32 0
  %1069 = load i8*, i8** %1068, align 8, !tbaa !24
  call void @free(i8* %1069) #9
  %1070 = call i32 @close(i32 %1052) #9
  call void @llvm.lifetime.end.p0i8(i64 56, i8* nonnull %26) #9
  call void @llvm.lifetime.end.p0i8(i64 12, i8* nonnull %25) #9
  %1071 = add i32 %1017, 16
  %1072 = call i32 @sleep(i32 2) #9
  %1073 = icmp slt i32 %1071, 0
  br i1 %1073, label %144, label %1074

1074:                                             ; preds = %1060
  %1075 = add nsw i32 %1071, %1008
  br label %1101

1076:                                             ; preds = %1003
  %1077 = sub i32 %1, %1008
  %1078 = icmp ult i32 %1077, 8
  br i1 %1078, label %46, label %1079

1079:                                             ; preds = %1076
  %1080 = sext i32 %1008 to i64
  %1081 = getelementptr inbounds i8, i8* %0, i64 %1080
  %1082 = bitcast i8* %1081 to i32*
  %1083 = load i32, i32* %1082, align 1
  %1084 = add nsw i32 %997, 12
  %1085 = sub i32 %1, %1084
  %1086 = icmp ult i32 %1085, %1083
  br i1 %1086, label %57, label %1087

1087:                                             ; preds = %1079
  %1088 = getelementptr inbounds i8, i8* %1081, i64 4
  %1089 = bitcast i8* %1088 to i32*
  %1090 = load i32, i32* %1089, align 1
  %1091 = sext i32 %1084 to i64
  %1092 = getelementptr inbounds i8, i8* %0, i64 %1091
  %1093 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([40 x i8], [40 x i8]* @.str.9, i64 0, i64 0), i32 %1090, i32 %1083) #9
  %1094 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %1095 = zext i32 %1083 to i64
  %1096 = call i64 @sendto(i32 %1094, i8* nonnull %1092, i64 %1095, i32 %1090, %struct.sockaddr* bitcast (%struct.sockaddr_in* @g_sockaddr to %struct.sockaddr*), i32 16) #9
  %1097 = trunc i64 %1096 to i32
  %1098 = icmp slt i32 %1097, 0
  br i1 %1098, label %72, label %1099

1099:                                             ; preds = %1087
  %1100 = add i32 %1083, %1084
  br label %1101

1101:                                             ; preds = %1099, %1074
  %1102 = phi i32 [ %1075, %1074 ], [ %1100, %1099 ]
  %1103 = add nuw i32 %33, 10
  %1104 = icmp eq i32 %1103, %21
  br i1 %1104, label %155, label %32, !llvm.loop !29
}

; Function Attrs: argmemonly nounwind willreturn
declare void @llvm.lifetime.start.p0i8(i64 immarg, i8* nocapture) #5

; Function Attrs: argmemonly nounwind willreturn
declare void @llvm.memcpy.p0i8.p0i8.i64(i8* noalias nocapture writeonly, i8* noalias nocapture readonly, i64, i1 immarg) #5

; Function Attrs: argmemonly nounwind willreturn
declare void @llvm.lifetime.end.p0i8(i64 immarg, i8* nocapture) #5

; Function Attrs: nounwind uwtable
define dso_local i32 @main(i32 %0, i8** nocapture readonly %1) local_unnamed_addr #0 {
  %3 = alloca %struct.stat, align 8
  %4 = bitcast %struct.stat* %3 to i8*
  call void @llvm.lifetime.start.p0i8(i64 144, i8* nonnull %4) #9
  %5 = icmp slt i32 %0, 2
  br i1 %5, label %6, label %8

6:                                                ; preds = %2
  %7 = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([10 x i8], [10 x i8]* @str.17, i64 0, i64 0))
  br label %31

8:                                                ; preds = %2
  %9 = getelementptr inbounds i8*, i8** %1, i64 1
  %10 = load i8*, i8** %9, align 8, !tbaa !31
  %11 = call i32 @stat(i8* %10, %struct.stat* nonnull %3) #9
  %12 = icmp eq i32 %11, 0
  br i1 %12, label %15, label %13

13:                                               ; preds = %8
  %14 = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([20 x i8], [20 x i8]* @str.16, i64 0, i64 0))
  br label %31

15:                                               ; preds = %8
  %16 = load i8*, i8** %9, align 8, !tbaa !31
  %17 = tail call i32 (i8*, i32, ...) @open(i8* %16, i32 0) #9
  %18 = icmp slt i32 %17, 0
  br i1 %18, label %19, label %21

19:                                               ; preds = %15
  %20 = tail call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([28 x i8], [28 x i8]* @str.15, i64 0, i64 0))
  br label %31

21:                                               ; preds = %15
  %22 = getelementptr inbounds %struct.stat, %struct.stat* %3, i64 0, i32 8
  %23 = load i64, i64* %22, align 8, !tbaa !32
  %24 = tail call noalias i8* @malloc(i64 %23) #9
  %25 = icmp eq i8* %24, null
  br i1 %25, label %31, label %26

26:                                               ; preds = %21
  %27 = tail call i64 @read(i32 %17, i8* nonnull %24, i64 %23) #9
  %28 = tail call i32 @close(i32 %17) #9
  %29 = trunc i64 %23 to i32
  %30 = tail call i32 @harness(i8* nonnull %24, i32 %29)
  br label %31

31:                                               ; preds = %21, %26, %19, %13, %6
  %32 = phi i32 [ -1, %6 ], [ -1, %13 ], [ -1, %19 ], [ 0, %26 ], [ 0, %21 ]
  call void @llvm.lifetime.end.p0i8(i64 144, i8* nonnull %4) #9
  ret i32 %32
}

; Function Attrs: nofree nounwind
declare dso_local i32 @stat(i8* nocapture readonly, %struct.stat* nocapture) local_unnamed_addr #1

; Function Attrs: nofree
declare dso_local i32 @open(i8* nocapture readonly, i32, ...) local_unnamed_addr #6

; Function Attrs: nofree nounwind
declare dso_local noalias i8* @malloc(i64) local_unnamed_addr #1

; Function Attrs: nofree
declare dso_local i64 @read(i32, i8* nocapture, i64) local_unnamed_addr #6

declare dso_local i64 @sendto(i32, i8*, i64, i32, %struct.sockaddr*, i32) local_unnamed_addr #4

; Function Attrs: nounwind
declare dso_local i64 @time(i64*) local_unnamed_addr #2

declare dso_local i32 @sleep(i32) local_unnamed_addr #4

; Function Attrs: nounwind
declare dso_local i32 @getpid() local_unnamed_addr #2

; Function Attrs: nofree nounwind
declare dso_local void @perror(i8* nocapture readonly) local_unnamed_addr #1

; Function Attrs: nounwind
declare dso_local i32 @bind(i32, %struct.sockaddr*, i32) local_unnamed_addr #2

; Function Attrs: nounwind
declare dso_local void @free(i8* nocapture) local_unnamed_addr #2

declare dso_local i64 @recvmsg(i32, %struct.msghdr*, i32) local_unnamed_addr #4

; Function Attrs: nounwind readnone speculatable willreturn
declare i16 @llvm.bswap.i16(i16) #7

; Function Attrs: nofree nounwind
declare i32 @puts(i8* nocapture readonly) local_unnamed_addr #8

attributes #0 = { nounwind uwtable "correctly-rounded-divide-sqrt-fp-math"="false" "disable-tail-calls"="false" "frame-pointer"="none" "less-precise-fpmad"="false" "min-legal-vector-width"="0" "no-infs-fp-math"="false" "no-jump-tables"="false" "no-nans-fp-math"="false" "no-signed-zeros-fp-math"="false" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "unsafe-fp-math"="false" "use-soft-float"="false" }
attributes #1 = { nofree nounwind "correctly-rounded-divide-sqrt-fp-math"="false" "disable-tail-calls"="false" "frame-pointer"="none" "less-precise-fpmad"="false" "no-infs-fp-math"="false" "no-nans-fp-math"="false" "no-signed-zeros-fp-math"="false" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "unsafe-fp-math"="false" "use-soft-float"="false" }
attributes #2 = { nounwind "correctly-rounded-divide-sqrt-fp-math"="false" "disable-tail-calls"="false" "frame-pointer"="none" "less-precise-fpmad"="false" "no-infs-fp-math"="false" "no-nans-fp-math"="false" "no-signed-zeros-fp-math"="false" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "unsafe-fp-math"="false" "use-soft-float"="false" }
attributes #3 = { argmemonly nounwind willreturn writeonly }
attributes #4 = { "correctly-rounded-divide-sqrt-fp-math"="false" "disable-tail-calls"="false" "frame-pointer"="none" "less-precise-fpmad"="false" "no-infs-fp-math"="false" "no-nans-fp-math"="false" "no-signed-zeros-fp-math"="false" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "unsafe-fp-math"="false" "use-soft-float"="false" }
attributes #5 = { argmemonly nounwind willreturn }
attributes #6 = { nofree "correctly-rounded-divide-sqrt-fp-math"="false" "disable-tail-calls"="false" "frame-pointer"="none" "less-precise-fpmad"="false" "no-infs-fp-math"="false" "no-nans-fp-math"="false" "no-signed-zeros-fp-math"="false" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="x86-64" "target-features"="+cx8,+fxsr,+mmx,+sse,+sse2,+x87" "unsafe-fp-math"="false" "use-soft-float"="false" }
attributes #7 = { nounwind readnone speculatable willreturn }
attributes #8 = { nofree nounwind }
attributes #9 = { nounwind }
attributes #10 = { cold nounwind }

!llvm.module.flags = !{!0}
!llvm.ident = !{!1}

!0 = !{i32 1, !"wchar_size", i32 4}
!1 = !{!"clang version 11.0.0 (https://github.com/aflgo/aflgo.git fa125da5d70621daf7141c6279877c97708c8c1f)"}
!2 = !{!3, !3, i64 0}
!3 = !{!"int", !4, i64 0}
!4 = !{!"omnipotent char", !5, i64 0}
!5 = !{!"Simple C/C++ TBAA"}
!6 = !{!7, !8, i64 0}
!7 = !{!"sockaddr_in", !8, i64 0, !8, i64 2, !9, i64 4, !4, i64 8}
!8 = !{!"short", !4, i64 0}
!9 = !{!"in_addr", !3, i64 0}
!10 = !{!7, !8, i64 2}
!11 = !{!12, !8, i64 0}
!12 = !{!"sockaddr_nl", !8, i64 0, !8, i64 2, !3, i64 4, !3, i64 8}
!13 = !{!14, !3, i64 0}
!14 = !{!"nlmsghdr", !3, i64 0, !8, i64 4, !8, i64 6, !3, i64 8, !3, i64 12}
!15 = !{!14, !8, i64 4}
!16 = !{!14, !8, i64 6}
!17 = !{!14, !3, i64 8}
!18 = !{!14, !3, i64 12}
!19 = !{!20, !22, i64 24}
!20 = !{!"msghdr", !21, i64 0, !3, i64 8, !21, i64 16, !22, i64 24, !21, i64 32, !22, i64 40, !3, i64 48}
!21 = !{!"any pointer", !4, i64 0}
!22 = !{!"long", !4, i64 0}
!23 = !{!20, !21, i64 16}
!24 = !{!25, !21, i64 0}
!25 = !{!"iovec", !21, i64 0, !22, i64 8}
!26 = !{!25, !22, i64 8}
!27 = distinct !{!27, !28}
!28 = !{!"llvm.loop.unroll.count", i32 10}
!29 = distinct !{!29, !30}
!30 = !{!"llvm.loop.unroll.disable"}
!31 = !{!21, !21, i64 0}
!32 = !{!33, !22, i64 48}
!33 = !{!"stat", !22, i64 0, !22, i64 8, !22, i64 16, !3, i64 24, !3, i64 28, !3, i64 32, !3, i64 36, !22, i64 40, !22, i64 48, !22, i64 56, !22, i64 64, !34, i64 72, !34, i64 88, !34, i64 104, !4, i64 120}
!34 = !{!"timespec", !22, i64 0, !22, i64 8}
