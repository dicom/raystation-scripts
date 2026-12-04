

def dynamic_round(value):
  '''Dynamically rounds a float to the position of the last non-zero decimal.

  Args:
    examination (PyScriptObject): A RayStation Examination instance.

  Returns:
    str: The rounded value as a string.
  '''
  return str(int(float(value)) if int(float(value)) == float(value) else float(value))
