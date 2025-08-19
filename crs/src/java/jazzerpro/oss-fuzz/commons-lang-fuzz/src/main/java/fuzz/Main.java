package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.apache.commons.lang3.SerializationException;
import org.apache.commons.lang3.SerializationUtils;

public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try {
            Integer choice = data.consumeInt(1, 4);
            byte[] byteArray = data.consumeRemainingAsBytes();

            switch (choice) {
                case 1:
                    SerializationUtils.clone(byteArray);
                    break;
                case 2:
                    SerializationUtils.roundtrip(byteArray);
                    break;
                case 3:
                    SerializationUtils.serialize(byteArray);
                    break;
                case 4:
                    SerializationUtils.deserialize(byteArray);
                    break;
            }
        } catch (SerializationException | NullPointerException | ClassCastException e) {
            // Known exception
        }
    }
}
