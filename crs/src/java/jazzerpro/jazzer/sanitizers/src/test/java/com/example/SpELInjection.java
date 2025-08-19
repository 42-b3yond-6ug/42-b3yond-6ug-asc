package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;

import org.springframework.expression.Expression;
import org.springframework.expression.ExpressionParser;
import org.springframework.expression.common.TemplateParserContext;
import org.springframework.expression.spel.standard.SpelExpressionParser;

public class SpELInjection {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        parseExpression(data.consumeRemainingAsAsciiString());
//        parseExpressionWithContext(data.consumeRemainingAsAsciiString());
    }

    private static void parseExpression(String input) {
        try {
            ExpressionParser parser = new SpelExpressionParser();
            Expression expression = parser.parseExpression(input);
            expression.getValue();
        } catch (Exception e) {
            // ignore
        }
    }

    private static void parseExpressionWithContext(String input) {
        try {
            ExpressionParser parser = new SpelExpressionParser();
            Expression expression = parser.parseExpression(input, new TemplateParserContext());
            expression.getValue();
        } catch (Exception e) {
            // ignore
        }
    }
}
