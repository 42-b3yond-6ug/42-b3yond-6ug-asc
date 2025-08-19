package com.code_intelligence.jazzer.sanitizers;

import com.code_intelligence.jazzer.api.HookType;
import com.code_intelligence.jazzer.api.Jazzer;
import com.code_intelligence.jazzer.api.MethodHook;
import com.code_intelligence.jazzer.sanitizers.utils.ReflectionUtils;
import org.xml.sax.InputSource;

import java.io.*;
import java.lang.invoke.MethodHandle;

@SuppressWarnings("unused")
public class XStreamDeserialization {
    private static final String XSTREAM_PAYLOAD = "<jaz.Zer serialization=\"custom\"><jaz.Zer/></jaz.Zer>";

    /**
     * XStream Deserialization
     */
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.thoughtworks.xstream.XStream",
            targetMethod = "fromXML",
            additionalClassesToHook = {"com.thoughtworks.xstream.XStream"}
    )
    public static void fromXML(MethodHandle handle, Object thisObject, Object[] args, int hookId) {
        Object obj = args[0];

        if (obj instanceof String) {
            Jazzer.guideTowardsEquality((String) obj, XSTREAM_PAYLOAD, hookId);
        } else if (obj instanceof Reader) {
            Reader originalReader = (Reader) obj;
            Reader fixedReader;

            if (originalReader.markSupported()) {
                fixedReader = originalReader;
            } else {
                fixedReader = new BufferedReader(originalReader);
            }

            args[0] = fixedReader;
            Utils.guideMarkableReaderTowardsEquality(fixedReader, XSTREAM_PAYLOAD.toCharArray(), hookId);
        } else if (obj instanceof InputStream) {
            InputStream originalInutStream = (InputStream) obj;
            InputStream fixedInputStream;

            if (originalInutStream.markSupported()) {
                fixedInputStream = originalInutStream;
            } else {
                fixedInputStream = new BufferedInputStream(originalInutStream);
            }

             args[0] = fixedInputStream;
            Utils.guideMarkableInputStreamTowardsEquality(fixedInputStream, XSTREAM_PAYLOAD.getBytes(), hookId);
        } else {
            // obj is instance of File or URL
            // we can't fuzz them
        }
    }

    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.sun.org.apache.xerces.internal.xni.parser.XMLParserConfiguration", // use the interface instead of the implementation
            targetMethod = "parse",
            targetMethodDescriptor = "(Lcom/sun/org/apache/xerces/internal/xni/parser/XMLInputSource;)V",
            additionalClassesToHook = {"com.sun.org.apache.xerces.internal.parsers.XMLParser"}
    )
    @MethodHook(
            type = HookType.BEFORE,
            targetClassName = "com.sun.org.apache.xerces.internal.parsers.AbstractSAXParser",
            targetMethod = "parse",
            targetMethodDescriptor = "(Lorg/xml/sax/InputSource;)V",
            additionalClassesToHook = {"com.sun.org.apache.xerces.internal.jaxp.SAXParserImpl$JAXPSAXParser"}
    )
    public static void parseHook(MethodHandle method, Object thisObject, Object[] arguments, int hookId) throws Throwable {
        InputStream originalInputStream;
        InputStream fixedInputStream;
        Reader originalReader;
        Reader fixedReader;

        if (arguments[0] instanceof InputSource) {
            originalInputStream = ((InputSource) arguments[0]).getByteStream();

            if (originalInputStream.markSupported()) {
                fixedInputStream = originalInputStream;
            } else {
                fixedInputStream = new BufferedInputStream(originalInputStream);
            }

            ((InputSource) arguments[0]).setByteStream(fixedInputStream);

            Utils.guideMarkableInputStreamTowardsEquality(fixedInputStream, XSTREAM_PAYLOAD.getBytes(), hookId);
        } else {
            originalInputStream = (InputStream) ReflectionUtils.getFieldValue(Class.forName("com.sun.org.apache.xerces.internal.xni.parser.XMLInputSource"), arguments[0], "fByteStream");

            if (originalInputStream != null) {
                if (originalInputStream.markSupported()) {
                    fixedInputStream = originalInputStream;
                } else {
                    fixedInputStream = new BufferedInputStream(originalInputStream);
                }

                ReflectionUtils.setFieldValue(Class.forName("com.sun.org.apache.xerces.internal.xni.parser.XMLInputSource"), arguments[0], "fByteStream", fixedInputStream);

                Utils.guideMarkableInputStreamTowardsEquality(fixedInputStream, XSTREAM_PAYLOAD.getBytes(), hookId);
            } else {
                originalReader = (Reader) ReflectionUtils.getFieldValue(Class.forName("com.sun.org.apache.xerces.internal.xni.parser.XMLInputSource"), arguments[0], "fCharStream");

                if (originalReader.markSupported()) {
                    fixedReader = originalReader;
                } else {
                    fixedReader = new BufferedReader(originalReader);
                }

                ReflectionUtils.setFieldValue(Class.forName("com.sun.org.apache.xerces.internal.xni.parser.XMLInputSource"), arguments[0], "fCharStream", fixedReader);

                Utils.guideMarkableReaderTowardsEquality(fixedReader, XSTREAM_PAYLOAD.toCharArray(), hookId);
            }
        }
    }

    @MethodHook(
            type = HookType.AFTER,
            targetClassName = "com.sun.org.apache.xerces.internal.util.DefaultErrorHandler",
            targetMethod = "<init>",
            additionalClassesToHook = {
                    "com.sun.org.apache.xerces.internal.util.DefaultErrorHandler",
                    "com.sun.org.apache.xerces.internal.util.ErrorHandlerWrapper"
            }
    )
    public static void errorHandlerHook(MethodHandle method, Object thisObject, Object[] arguments, int hookId, Object returnValue) {
        ReflectionUtils.setFieldValue(thisObject, "fOut", new PrintWriter(new StringWriter()));
    }
}
