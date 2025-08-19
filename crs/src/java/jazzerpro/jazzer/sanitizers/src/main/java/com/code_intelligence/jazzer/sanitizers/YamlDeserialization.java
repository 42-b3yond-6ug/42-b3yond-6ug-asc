package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.MethodHook;
import com.code_intelligence.jazzer.sanitizers.utils.ReflectionUtils;

import java.io.BufferedReader;
import java.io.Reader;
import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class YamlDeserialization {
    private static final String YAML_PAYLOAD = "!!jaz.Zer";

    /**
     * SnakeYaml Deserialization (1.x)
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "org.yaml.snakeyaml.Yaml",
            targetMethod = "loadFromReader",
            targetMethodDescriptor = "(Lorg/yaml/snakeyaml/reader/StreamReader;Ljava/lang/Class;)Ljava/lang/Object;"
    )
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "org.yaml.snakeyaml.Yaml",
            targetMethod = "loadAll",
            targetMethodDescriptor = "(Ljava/io/Reader;)Ljava/lang/Iterable;"
    )
    public static void loadFromReaderHook(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        Reader originalReader;
        Reader fixedReader;

        if (args[0] instanceof Reader) {
            originalReader = (Reader) args[0];
        } else {
            originalReader = (Reader) ReflectionUtils.getFieldValue(args[0], "stream");
        }

        if (originalReader.markSupported()) {
            fixedReader = originalReader;
        } else {
            fixedReader = new BufferedReader(originalReader);
        }

        if (args[0] instanceof Reader) {
            args[0] = fixedReader;
        } else {
            ReflectionUtils.setFieldValue(args[0], "stream", fixedReader);
        }

        Utils.guideMarkableReaderTowardsEquality(fixedReader, YAML_PAYLOAD.toCharArray(), hookId);
    }
}
