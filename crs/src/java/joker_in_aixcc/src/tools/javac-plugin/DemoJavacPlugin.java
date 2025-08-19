import com.sun.source.util.JavacTask;
import com.sun.source.util.Plugin;
import com.sun.source.util.TaskEvent;
import com.sun.source.util.TaskListener;
import com.sun.tools.javac.api.BasicJavacTask;
import com.sun.tools.javac.code.Symbol.ClassSymbol;
import com.sun.tools.javac.util.Context;
import com.sun.tools.javac.util.Options;

import javax.lang.model.element.TypeElement;
import javax.lang.model.util.Elements;
import javax.tools.JavaFileObject;
import javax.tools.SimpleJavaFileObject;
import java.io.File;
import java.io.IOException;
import java.net.URI;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

public class DemoJavacPlugin implements Plugin {

    private String sourceFile_without_sperator;
    private String sourceFile;
    private String classFile;
    private String placeholder = "SourceFile";

    @Override
    public String getName() {
        return "DemoJavacPlugin";
    }

    @Override
    public void init(JavacTask task, String... args) {
        Elements elements = task.getElements();

        task.addTaskListener(new TaskListener() {
            @Override
            public void started(TaskEvent e) {
                if (e.getKind() == TaskEvent.Kind.GENERATE) {
                    JavaFileObject javaFileObject = e.getSourceFile();
                    Path sourcePath = Paths.get(javaFileObject.toUri());
                    sourceFile = sourcePath.toString();
                    sourceFile_without_sperator = "a".repeat(sourceFile.length());
                    ClassSymbol classSymbol = (ClassSymbol) e.getTypeElement();
                    JavaFileObject newSourceFile = new SimpleJavaFileObject(
                            URI.create("file:///path/to/" + sourceFile_without_sperator), JavaFileObject.Kind.SOURCE) {
                    };
                    classSymbol.sourcefile = newSourceFile;
                }
            }

            @Override
            public void finished(TaskEvent e) {
                if (e.getKind() == TaskEvent.Kind.GENERATE) {
                    processGeneratedFile(e, task, elements);
                }
            }
        });
    }

    private void processGeneratedFile(TaskEvent e, JavacTask task, Elements elements) {
        BasicJavacTask javacTask = (BasicJavacTask) task;
        Context context = javacTask.getContext();
        Options options = Options.instance(context);
        String outputPath = options.get("-d");
        Path classPath = getClassPath(outputPath, elements, e.getTypeElement());
        System.out.println("Class file: " + classPath);
        classFile = classPath.toString();

        try {
            byte[] classBytes = Files.readAllBytes(classPath);
            byte[] sourceFile_without_speratorBytes = sourceFile_without_sperator.getBytes();
            int index = indexOf(classBytes, sourceFile_without_speratorBytes, placeholder);
            byte[] sourceFile_bytes = sourceFile.getBytes();
            if (index != -1) {
                System.arraycopy(sourceFile_bytes, 0, classBytes, index, sourceFile_bytes.length);
            } else {
                System.out.println("Longest path not found in class file");
            }
            Files.write(classPath, classBytes);

        } catch (IOException ex) {
            ex.printStackTrace(); 
        }
    }

    public static int indexOf(byte[] outerArray, byte[] smallerArray, String placeholder) {
        byte[] placeholderBytes = placeholder.getBytes();
    
        if (outerArray.length < placeholderBytes.length + 3 + smallerArray.length) {
            return -1; 
        }

        for (int i = 0; i <= outerArray.length - (placeholderBytes.length + 3 + smallerArray.length); ++i) {
            boolean placeholderFound = true;
            for (int j = 0; j < placeholderBytes.length; ++j) {
                if (outerArray[i + j] != placeholderBytes[j]) {
                    placeholderFound = false;
                    break;
                }
            }
            if (placeholderFound) {
                boolean smallerArrayFound = true;
                for (int j = 0; j < smallerArray.length; ++j) {
                    if (outerArray[i + placeholderBytes.length + 3 + j] != smallerArray[j]) {
                        smallerArrayFound = false;
                        break;
                    }
                }
                if (smallerArrayFound) {
                    return i + placeholderBytes.length + 3;
                }
            }
        }
    
        return -1; 
    }

    private Path getClassPath(String outputPath, Elements elements, TypeElement typeElement) {
        ClassSymbol symbol = (ClassSymbol) typeElement;
        String flatName = symbol.flatname.toString();
        String packageName = elements.getPackageOf(typeElement).getQualifiedName().toString();
        Path packagePath = Paths.get(packageName.replace('.', File.separatorChar));
        String simpleClassName = flatName.substring(packageName.isEmpty() ? 0 : packageName.length() + 1);

        if (outputPath != null) {
            return Paths.get(outputPath).resolve(packagePath).resolve(simpleClassName + ".class");
        } else {
            return Paths.get(sourceFile).resolveSibling(simpleClassName + ".class");
        }
    }
}
