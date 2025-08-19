package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.MethodHook;

import java.io.BufferedReader;
import java.io.Reader;
import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class VelocityInjection {
    private static final String VELOCITY_PAYLOAD = "#set($x=\"\");$x.getClass().forName(\"jaz.Zer\").newInstance()";

    /**
     * Velocity Template Injection
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "org.apache.velocity.runtime.RuntimeInstance",
            targetMethod = "evaluate",
            targetMethodDescriptor = "(Lorg/apache/velocity/context/Context;Ljava/io/Writer;Ljava/lang/String;Ljava/io/Reader;)Z",
            additionalClassesToHook = {
                    "org.apache.velocity.app.VelocityEngine",
                    "org.apache.velocity.runtime.RuntimeInstance"
            }
    )
    public static void evaluateHook(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        Reader originalReader = (Reader) args[3];
        Reader fixedReader;

        if (originalReader.markSupported()) {
            fixedReader = originalReader;
        } else {
            fixedReader = new BufferedReader(originalReader);
        }

        args[3] = fixedReader;
        Utils.guideMarkableReaderTowardsEquality(fixedReader, VELOCITY_PAYLOAD.toCharArray(), hookId);
    }
}
