package com.code_intelligence.jazzer.sanitizers

import com.code_intelligence.jazzer.api.HookType
import com.code_intelligence.jazzer.api.MethodHook
import java.io.BufferedInputStream
import java.io.InputStream
import java.lang.invoke.MethodHandle
import java.util.*

@Suppress("unused_parameter", "unused")
object KryoDeserialization {
    /**
     * Kryo Deserialization
     *
     * Kryo supports different serialization strategies
     *
     *   field based (reflection)
     *   bean property based (getter and setter)
     *
     * Kryo also supports using Java native serialization strategy (ObjectInputStream and ObjectOutputStream)
     *
     * The default serializer can be specified by calling `setDefaultSerializer(Class<? extends Serializer> serializer)`
     *
     * In higher version of Kryo, every non-primitive class is required to be registered before deserialization
     *
     * or just call `setRegistrationRequired(false)` to disable the restriction
     */

    private var lockMap : ThreadLocal<WeakHashMap<Any, InputStream>> =
        ThreadLocal.withInitial {
            WeakHashMap<Any, InputStream>()
        }

    private val SERIALIZED_JAZ_ZER_INSTANCE = byteArrayOf(1, 0, 106, 97, 118, 97, 46, 117, 116, 105, 108, 46, 72, 97, 115, 104, 77, 97, -16, 3, 1, 1, 106, 97, 122, 46, 90, 101, -14, 2, -10, 1, 1, 1, 2, -10, 1)

    @MethodHook(
        type = HookType.BEFORE,
        targetClassName = "com.esotericsoftware.kryo.io.Input",
        targetMethod = "<init>",
        targetMethodDescriptor = "(Ljava/io/InputStream;)V",
    )
    @JvmStatic
    fun kryoInputInitBeforeHook(method: MethodHandle?, alwaysNull: Any?, args: Array<Any?>, hookId: Int) {
        val originalInputStream = args[0] as? InputStream ?: return
        val fixedInputStream = if (originalInputStream.markSupported()) {
            originalInputStream
        } else {
            BufferedInputStream(originalInputStream)
        }
        args[0] = fixedInputStream
    }

    @MethodHook(
        type = HookType.AFTER,
        targetClassName = "com.esotericsoftware.kryo.io.Input",
        targetMethod = "<init>",
        targetMethodDescriptor = "(Ljava/io/InputStream;)V",
    )
    @JvmStatic
    fun kryoInputInitAfterHook(method: MethodHandle?, thisObject: Any?, args: Array<Any?>, hookId: Int, alwaysNull: Any?) {
        val inputStream = args[0] as? InputStream ?: return
        check(inputStream.markSupported()) {
            "KryoInput#<init> AFTER hook reached with null or non-markable input stream"
        }

        lockMap.get()[this] = inputStream
        guideMarkableInputStreamTowardsEquality(inputStream, SERIALIZED_JAZ_ZER_INSTANCE, hookId)
    }

    @MethodHook(
        type = HookType.BEFORE,
        targetClassName = "com.esotericsoftware.kryo.Kryo",
        targetMethod = "readClassAndObject",
        targetMethodDescriptor = "(Lcom/esotericsoftware/kryo/io/Input;)Ljava/lang/Object;",
    )
    @JvmStatic
    fun readClassAndObjectBeforeHook(method: MethodHandle?, thisObject: Any?, args: Array<Any?>, hookId: Int) {
        val inputStream = lockMap.get()[thisObject]
        if (inputStream?.markSupported() != true) return
        guideMarkableInputStreamTowardsEquality(inputStream, SERIALIZED_JAZ_ZER_INSTANCE, hookId);
    }
}