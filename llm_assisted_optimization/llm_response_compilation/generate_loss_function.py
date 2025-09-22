import numpy as np
from . import string_compilation_methods as str_methods


def generate_loss_function(loss_description,llm_model):
    loss_system_prompt= """SYSTEM PROMPT: You are a helpful assistant that creates loss functions based on user description of an optimization problem.
        The user will provide a description of the problem you will then generate a mathematical expression define to be the loss function
        for now assume only one dimensional outputs
        please return two items. the function expression (a str),
        and the list of variables used in the function as a string using the same syntax python set of strings.

        for processing place these strings between the tags below
        EXPRESSION[expression_str]ENDEXPRESSION
        VARIABLES[set_of_variable_names]ENDVARIABLES

        for example if the user says "minimize the squared distance from 5" you might return
        EXPRESSION[(x-5)**2]ENDEXPRESSION
        VARIABLES[{'x'}]ENDVARIABLES
        make sure the expression is valid python syntax and only uses basic arithmetic operations
        below are the allowed operations 
        #- Allowed AST nodes: Expression, BinOp, UnaryOp, Constant/Num, Name (if in allowed_names), Load
        - Allowed operators: + - * / // % **
        if the description has any variables you will need to define those variables  below will be context helpful in providing the loss function"""

    loss_function_str = llm_model.generate(loss_system_prompt + loss_description)



    return loss_function_str


def parse_loss_function(loss_function_str):
    """
    parse the loss function string into a callable function and list of variables
    """
    expression_str = str_methods.extract_between_tags(loss_function_str, "EXPRESSION[", "]ENDEXPRESSION")
    variables_str = str_methods.extract_between_tags(loss_function_str, "VARIABLES[", "]ENDVARIABLES")
    variables = eval(variables_str)  # convert string representation of set to actual set

    # create a callable function from the expression
    def loss_function(**kwargs):
        # ensure all required variables are provided
        if not variables.issubset(kwargs.keys()):
            missing = variables - kwargs.keys()
            raise ValueError(f"Missing variables for loss function: {missing}")
        return eval(expression, {}, kwargs)

    return loss_function, variables

