package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import com.zaxxer.hikari.util.PropertyElf;
import java.util.Properties;

public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try{
            Properties properties = new Properties();
            properties.setProperty("string", data.consumeString(15));
            properties.setProperty("testObject", data.consumeString(100));
            properties.setProperty("shortRaw", data.consumeString(5));
            properties.setProperty("charArray", data.consumeString(15));
            TestObject testObject = new TestObject();
            PropertyElf.setTargetFromProperties(testObject, properties);
        }
        catch (java.lang.RuntimeException e) {}
    }
}