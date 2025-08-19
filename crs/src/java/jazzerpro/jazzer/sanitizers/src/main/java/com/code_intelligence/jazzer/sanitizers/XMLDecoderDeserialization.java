package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.MethodHook;

import java.io.*;
import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class XMLDecoderDeserialization {
    private static final String XML_PAYLOAD = "<java><object class=\"jaz.Zer\"></object></java>";

    /**
     * XMLDecoder Deserialization
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "java.beans.XMLDecoder",
            targetMethod = "<init>",
            targetMethodDescriptor = "(Ljava/io/InputStream;)V"
    )
    public static void xmlDecoderConstructorHook(MethodHandle method, Object thisObject, Object[] args, int hookId) {
        InputStream originalInputStream = (InputStream) args[0];
        InputStream fixedInputStream;

        if (originalInputStream.markSupported()) {
            fixedInputStream = originalInputStream;
        } else {
            fixedInputStream = new BufferedInputStream(originalInputStream);
        }

        args[0] = fixedInputStream;
        Utils.guideMarkableInputStreamTowardsEquality(fixedInputStream, XML_PAYLOAD.getBytes(), hookId);
    }
}
