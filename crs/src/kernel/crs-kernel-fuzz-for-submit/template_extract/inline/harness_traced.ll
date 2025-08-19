; ModuleID = 'harness.ll'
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

17:                                               ; preds = %14, %4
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

32:                                               ; preds = %261, %24
  %33 = phi i32 [ 0, %24 ], [ %263, %261 ]
  %34 = phi i32 [ 4, %24 ], [ %262, %261 ]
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

46:                                               ; preds = %236, %43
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

57:                                               ; preds = %239, %49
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

72:                                               ; preds = %247, %60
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

128:                                              ; preds = %217, %214, %180, %125, %122, %88
  %129 = phi i8* [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %180 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.11, i64 0, i64 0), %88 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %214 ], [ getelementptr inbounds ([5 x i8], [5 x i8]* @.str.12, i64 0, i64 0), %122 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %217 ], [ getelementptr inbounds ([7 x i8], [7 x i8]* @.str.13, i64 0, i64 0), %125 ]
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

144:                                              ; preds = %220, %174, %169, %130, %128, %82, %77
  %145 = call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([28 x i8], [28 x i8]* @str.14, i64 0, i64 0))
  br label %159

146:                                              ; preds = %130
  %147 = add nsw i32 %141, %42
  br label %151

148:                                              ; preds = %163, %37
  %149 = phi i32 [ %41, %37 ], [ %167, %163 ]
  %150 = call i32 (i8*, ...) @printf(i8* nonnull dereferenceable(1) getelementptr inbounds ([29 x i8], [29 x i8]* @.str.4, i64 0, i64 0), i32 %149)
  br label %159

151:                                              ; preds = %146, %75
  %152 = phi i32 [ %147, %146 ], [ %76, %75 ]
  %153 = or i32 %33, 1
  %154 = icmp eq i32 %153, %21
  br i1 %154, label %155, label %160, !llvm.loop !27

155:                                              ; preds = %261, %151, %19
  %156 = call i32 @puts(i8* nonnull dereferenceable(1) getelementptr inbounds ([25 x i8], [25 x i8]* @str, i64 0, i64 0))
  %157 = load i32, i32* @g_sockfd, align 4, !tbaa !2
  %158 = call i32 @close(i32 %157) #9
  br label %159

159:                                              ; preds = %160, %155, %148, %144, %72, %57, %46, %32, %17, %14, %10, %2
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
  br i1 %264, label %155, label %32, !llvm.loop !29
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

31:                                               ; preds = %26, %21, %19, %13, %6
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
!28 = !{!"llvm.loop.unroll.count", i32 2}
!29 = distinct !{!29, !30}
!30 = !{!"llvm.loop.unroll.disable"}
!31 = !{!21, !21, i64 0}
!32 = !{!33, !22, i64 48}
!33 = !{!"stat", !22, i64 0, !22, i64 8, !22, i64 16, !3, i64 24, !3, i64 28, !3, i64 32, !3, i64 36, !22, i64 40, !22, i64 48, !22, i64 56, !22, i64 64, !34, i64 72, !34, i64 88, !34, i64 104, !4, i64 120}
!34 = !{!"timespec", !22, i64 0, !22, i64 8}
