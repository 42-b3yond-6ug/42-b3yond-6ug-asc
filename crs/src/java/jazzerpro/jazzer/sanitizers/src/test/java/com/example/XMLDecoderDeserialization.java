package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;

import java.beans.XMLDecoder;
import java.io.ByteArrayInputStream;

public class XMLDecoderDeserialization {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        String input = data.consumeRemainingAsAsciiString();

        try (ByteArrayInputStream bais = new ByteArrayInputStream(input.getBytes())) {
            XMLDecoder decoder = new XMLDecoder(bais);
            decoder.readObject();
        } catch (Exception e) {
            // ignore
        }
    }
}
