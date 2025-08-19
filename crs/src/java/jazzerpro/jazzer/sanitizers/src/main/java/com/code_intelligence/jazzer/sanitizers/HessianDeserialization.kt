package com.code_intelligence.jazzer.sanitizers

import com.code_intelligence.jazzer.api.HookType
import com.code_intelligence.jazzer.api.MethodHook
import com.code_intelligence.jazzer.api.MethodHooks
import java.io.BufferedInputStream
import java.io.InputStream
import java.lang.invoke.MethodHandle
import java.util.WeakHashMap

@Suppress("unused_parameter", "unused")
object HessianDeserialization {

    /**
     * Hessian Deserialization
     */

    private var lockMap : ThreadLocal<WeakHashMap<Any, InputStream>> =
        ThreadLocal.withInitial {
            WeakHashMap<Any, InputStream>()
        }

    // for some reason, here we use the byte array that has already been serialized directly

    // for HessianInput (version 1)
    private val SERIALIZED_JAZ_ZER_INSTANCE_V1 = byteArrayOf(86, 116, 0, 7, 106, 97, 122, 46, 90, 101, 114, 108, 0, 0, 0, 0, 122)
    // for Hessian2Input (version 2)
    private val SERIALIZED_JAZ_ZER_INSTANCE_V2 = byteArrayOf(112, 7, 106, 97, 122, 46, 90, 101, 114)

    @MethodHooks(
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.caucho.hessian.io.HessianInput",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        ),
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.caucho.hessian.io.Hessian2Input",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        ),
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.alibaba.com.caucho.hessian.io.HessianInput",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        ),
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.alibaba.com.caucho.hessian.io.Hessian2Input",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        )
    )
    @JvmStatic
    fun hessianInputInitBeforeHook(method: MethodHandle?, alwaysNull: Any?, args: Array<Any?>, hookId: Int) {
        val originalInputStream = args[0] as? InputStream ?: return
        val fixedInputStream = if (originalInputStream.markSupported()) {
            originalInputStream
        } else {
            BufferedInputStream(originalInputStream)
        }
        args[0] = fixedInputStream
    }

    @MethodHooks(
        MethodHook(
            type = HookType.AFTER,
            targetClassName = "com.caucho.hessian.io.HessianInput",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        ),
        MethodHook(
            type = HookType.AFTER,
            targetClassName = "com.caucho.hessian.io.Hessian2Input",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        ),
        MethodHook(
            type = HookType.AFTER,
            targetClassName = "com.alibaba.com.caucho.hessian.io.HessianInput",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        ),
        MethodHook(
            type = HookType.AFTER,
            targetClassName = "com.alibaba.com.caucho.hessian.io.Hessian2Input",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V",
        )
    )
    @JvmStatic
    fun hessianInputInitAfterHook(method: MethodHandle?, thisObject: Any?, args: Array<Any?>, hookId: Int, alwaysNull: Any?) {
        val inputStream = args[0] as? InputStream
        check(inputStream?.markSupported() == true) {
            "HessianInput/Hessian2Input#<init> AFTER hook reached with null or non-markable input stream"
        }
        lockMap.get()[thisObject] = inputStream

        // make sure we are guiding the inputStream towards the expected serialized data again in the constructor
        // because there are lots of sinks to be hooked, not just readObject
        if (thisObject?.javaClass?.name == "com.caucho.hessian.io.HessianInput") {
            inputStream?.let { guideMarkableInputStreamTowardsEquality(it, SERIALIZED_JAZ_ZER_INSTANCE_V1, hookId) }
        } else {
            inputStream?.let { guideMarkableInputStreamTowardsEquality(it, SERIALIZED_JAZ_ZER_INSTANCE_V2, hookId) }
        }
    }

    @MethodHooks(
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.caucho.hessian.io.HessianInput",
            targetMethod = "readObject",
            targetMethodDescriptor = "()Ljava/lang/Object;",
        ),
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.caucho.hessian.io.Hessian2Input",
            targetMethod = "readObject",
            targetMethodDescriptor = "()Ljava/lang/Object;",
        ),
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.alibaba.com.caucho.hessian.io.HessianInput",
            targetMethod = "readObject",
            targetMethodDescriptor = "()Ljava/lang/Object;",
        ),
        MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.alibaba.com.caucho.hessian.io.Hessian2Input",
            targetMethod = "readObject",
            targetMethodDescriptor = "()Ljava/lang/Object;",
        )
    )
    @JvmStatic
    fun readObjectBeforeHook(method: MethodHandle?, thisObject: Any?, args: Array<Any?>, hookId: Int) {
        val inputStream = lockMap.get()[thisObject]
        if (inputStream?.markSupported() != true) return

        if (thisObject?.javaClass?.name == "com.caucho.hessian.io.HessianInput") {
            guideMarkableInputStreamTowardsEquality(inputStream, SERIALIZED_JAZ_ZER_INSTANCE_V1, hookId)
        } else {
            guideMarkableInputStreamTowardsEquality(inputStream, SERIALIZED_JAZ_ZER_INSTANCE_V2, hookId)
        }
    }
}