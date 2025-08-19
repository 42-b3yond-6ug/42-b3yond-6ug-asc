package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;

import java.io.StringReader;
import java.io.IOException;
import java.util.logging.Level;
import java.util.logging.Logger;

import org.w3c.dom.Document;
import org.xml.sax.InputSource;
import org.xml.sax.SAXException;

import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.parsers.DocumentBuilder;

import org.apache.commons.jxpath.JXPathContext;
import org.apache.commons.jxpath.JXPathException;


public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        Logger.getLogger("").setLevel(Level.OFF);

        DocumentBuilder builder = null;
        Document doc = null;
        try {
            DocumentBuilderFactory factory = DocumentBuilderFactory.newInstance();
            factory.setValidating(data.consumeBoolean());
            factory.setNamespaceAware(data.consumeBoolean());
            factory.setExpandEntityReferences(data.consumeBoolean());
            builder = factory.newDocumentBuilder();
        } catch (Exception parserConfigurationException) {
        }

        try {
            doc = builder.parse(new InputSource(new StringReader(data.consumeString(2000))));
        } catch (SAXException | IOException e) {
        }

        JXPathContext context = JXPathContext.newContext(doc);
        try {
            context.selectNodes(data.consumeRemainingAsString());
        } catch (JXPathException e) {
        }
    }
}
