package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.reflections.util.ConfigurationBuilder;
import org.reflections.util.ClasspathHelper;
import org.reflections.util.FilterBuilder;

public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try{
            ConfigurationBuilder config = ConfigurationBuilder.build(data.consumeString(20));
            ClasspathHelper.forPackage(data.consumeString(20));
            new FilterBuilder().includePackage(data.consumeRemainingAsString());
            config.getUrls();
            config.getInputsFilter();
            config.getScanners();
        }
        catch (org.reflections.ReflectionsException e) {}
    }
}
