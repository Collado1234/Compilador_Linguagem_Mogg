from compiler.core.token import TokenType

GRAMMAR = {
    "program": [
        [TokenType.KW_PROGRAM, TokenType.IDENTIFIER, TokenType.SEMICOLON, "block", TokenType.DOT]
    ],

    "block": [
        ["variable_declaration_part", "procedure_declaration_part", "compound_statement"]
    ],

    "variable_declaration_part": [
        [],
        ["variable_declaration", TokenType.SEMICOLON, "variable_declaration_part"]
    ],

    "variable_declaration": [
        ["type", "identifier_list"]
    ],

    "type": [
        [TokenType.KW_INT],
        [TokenType.KW_BOOLEAN]
    ],

    "identifier_list": [
        [TokenType.IDENTIFIER],
        [TokenType.IDENTIFIER, TokenType.COMMA, "identifier_list"]
    ],

    "procedure_declaration_part": [
        [],
        ["procedure_declaration", TokenType.SEMICOLON, "procedure_declaration_part"]
    ],

    "procedure_declaration": [
        [TokenType.KW_PROCEDURE, TokenType.IDENTIFIER, "formal_parameters", TokenType.SEMICOLON, "block"]
    ],

    "formal_parameters": [
        [],
        [TokenType.LEFT_PAREN, "formal_parameters_section", "formal_parameters_section_list", TokenType.RIGHT_PAREN]
    ],

    "formal_parameters_section_list": [
        [],
        [TokenType.SEMICOLON, "formal_parameters_section", "formal_parameters_section_list"]
    ],

    "formal_parameters_section": [
        ["identifier_list", TokenType.COLON, TokenType.IDENTIFIER],
        [TokenType.KW_VAR, "identifier_list", TokenType.COLON, TokenType.IDENTIFIER]
    ],

    "compound_statement": [
        [TokenType.KW_BEGIN, "command", TokenType.KW_END],
        [TokenType.KW_BEGIN, "command", "command_list", TokenType.KW_END]
    ],

    "command_list": [
        [],
        [TokenType.SEMICOLON, "command", "command_list"]
    ],

    "command": [
        ["assignment_statement"],
        ["procedure_call_statement"],
        ["compound_statement"],
        ["conditional_statement"],
        ["loop_statement"]
    ],

    "assignment_statement": [
        ["variable", TokenType.OP_ASSIGN, "expression"]
    ],

    "procedure_call_statement": [
        [TokenType.IDENTIFIER],
        [TokenType.IDENTIFIER, TokenType.LEFT_PAREN, "expression_list", TokenType.RIGHT_PAREN]
    ],

    "conditional_statement": [
        [TokenType.KW_IF, "expression", TokenType.KW_THEN, "command"],
        [TokenType.KW_IF, "expression", TokenType.KW_THEN, "command", TokenType.KW_ELSE, "command"]
    ],

    "loop_statement": [
        [TokenType.KW_WHILE, "expression", TokenType.KW_DO, "command"]
    ],

    "expression": [
        ["simple_expression"],
        ["simple_expression", "relational_operator", "simple_expression"]
    ],

    "relational_operator": [
        [TokenType.OP_EQ],
        [TokenType.OP_NEQ],
        [TokenType.OP_LT],
        [TokenType.OP_GT],
        [TokenType.OP_LE],
        [TokenType.OP_GE]
    ],

    "simple_expression": [
        ["term", "simple_expression_list"],
        [TokenType.OP_ADD, "term", "simple_expression_list"],
        [TokenType.OP_SUB, "term", "simple_expression_list"]
    ],

    "simple_expression_list": [
        [],
        [TokenType.OP_ADD, "term", "simple_expression_list"],
        [TokenType.OP_SUB, "term", "simple_expression_list"],
        [TokenType.KW_OR, "term", "simple_expression_list"]
    ],

    "term": [
        ["factor", "term_list"]
    ],

    "term_list": [
        [],
        [TokenType.OP_MUL, "factor", "term_list"],
        [TokenType.OP_DIV, "factor", "term_list"],
        [TokenType.KW_AND, "factor", "term_list"]
    ],

    "factor": [
        ["variable"],
        ["number"],
        [TokenType.LEFT_PAREN, "expression", TokenType.RIGHT_PAREN],
        [TokenType.KW_NOT, "factor"],
        [TokenType.KW_TRUE],
        [TokenType.KW_FALSE]
    ],

    "variable": [
        [TokenType.IDENTIFIER],
        [TokenType.IDENTIFIER, TokenType.LEFT_BRACKET, "expression", TokenType.RIGHT_BRACKET]
    ],

    "expression_list": [
        ["expression"],
        ["expression", TokenType.COMMA, "expression_list"]
    ],

    "number": [
        [TokenType.INTEGER],
        [TokenType.REAL]
    ]
}