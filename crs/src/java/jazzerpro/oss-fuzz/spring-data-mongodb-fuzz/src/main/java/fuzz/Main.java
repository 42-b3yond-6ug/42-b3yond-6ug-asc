package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.springframework.data.mongodb.util.json.ParameterBindingJsonReader;

public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try (ParameterBindingJsonReader reader = new ParameterBindingJsonReader(data.consumeRemainingAsString())) {
            reader.doReadDecimal128();
            reader.getMark();
            reader.readBsonType();
        } catch (Exception e) {}
    }
}
