
class Property(object):
  '''Handles choices for usage with RadioButton.'''

  def __init__(self, name, value, parent=None, next_category=None, default=False):
    '''Initializes the FractionationFrame instance with the relevant parameters.

    Args:
      name (str): The text visible on the radio button in the GUI.
      value (str): The corresponding code string for the item.
      parent (Property): A parenty Property instance (if any).
        Defaults to None.
      next_category (str): Name of next category following this choice (if any).
        Defaults to None.
      default (bool): True if this particular item is the default choice.
        Defaults to False.
    '''
    self.children = []
    self.name = name
    self.value = value
    self.next_category=next_category
    self.default = default
    if parent:
      parent.children.append(self)
