package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import com.thoughtworks.xstream.XStream;
import com.thoughtworks.xstream.security.AnyTypePermission;


public class XStreamDeserialization {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) throws Exception {
        try {
            XStream xStream = new XStream();
            xStream.addPermission(AnyTypePermission.ANY);
            xStream.fromXML(data.consumeRemainingAsAsciiString());
        } catch (Exception e) {
            // ignore
        }
    }
}
