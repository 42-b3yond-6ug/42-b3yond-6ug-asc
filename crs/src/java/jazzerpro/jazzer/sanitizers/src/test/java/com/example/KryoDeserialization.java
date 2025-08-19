package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import com.esotericsoftware.kryo.Kryo;
import com.esotericsoftware.kryo.io.Input;

import java.io.ByteArrayInputStream;

public class KryoDeserialization {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) throws Exception {
        try (Input input = new Input(new ByteArrayInputStream(data.consumeRemainingAsBytes()))) {
            Kryo kryo = new Kryo();
            kryo.setRegistrationRequired(false);
            kryo.readClassAndObject(input);
        } catch (Throwable e) {
            // ignore
        }
    }
}
