
class RadioButton(object):
  '''Handles parameters for radio buttons.'''

  def __init__(self, text, label, elements, default=None, parent=None):
    '''Initializes the FractionationFrame instance with the relevant parameters.

    Args:
      text (str): The title of the GUI window.
      label (str): The headline listed above the radiobutton choices.
      elements (list[Property]): A list of Property instances making up the selection.
      default (bool): True if this particular item is the default choice.
        Defaults to None.
      parent (Property): A parenty Property instance (if any).
        Defaults to None.
    '''
    self.text = text
    self.label = label
    self.elements = elements
    self.default = default
    self.children = []
    if parent:
      parent.children.append(self)
