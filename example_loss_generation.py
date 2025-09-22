import llm_assisted_optimization.genAI.llm_methods as llm_methods
import llm_assisted_optimization.llm_response_compilation.generate_loss_function as gen_loss_func

#import llm_assisted_optimization.core as core

llm = llm_methods.SimpleGenAI(model="gemini-2.5-flash")


loss_description="can you give me a good loss function to best select a used car"

print("generating loss function")
car_loss_string_raw=gen_loss_func.generate_loss_function(loss_description, llm)

print(car_loss_string_raw)

print("parsing loss function")

car_loss_function, car_loss_variables=gen_loss_func.parse_loss_function(car_loss_string_raw)

print("loss function variables:", car_loss_variables)
#print("loss function example evaluation:", car_loss_function(x=5))

# mine the data