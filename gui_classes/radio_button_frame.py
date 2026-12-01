# Import system libraries:
from tkinter import *
from tkinter import messagebox


class RadioButtonFrame(Frame):
  '''Handles the setup of a radio button GUI, used for a single choice selection list.'''

  def __init__(self, root, radio_button):
    '''Initializes the RadioButtonFrame instance with the relevant parameters.

    Args:
      root (Tk): A Tk root window instance.
      radio_button (RadioButton): A RadioButton instance.
    '''
    Frame.__init__(self, root, bg='white')
    self.ok = False
    self.radio_button = radio_button
    self.create_widgets()
    # Parameters for h = height, w = width of window, as well as location on the screen: x and y
    h = len(self.radio_button.elements)*28 + 110
    w = 350
    x = 1100
    y = 500
    # Set these parameters
    root.geometry('%dx%d+%d+%d' % (w, h, x, y))
    # Title of window
    root.title(self.radio_button.text)
    # Set the background to white
    root.configure(bg = 'white')

  def cancel_clicked(self, event = None):
    '''Handles the event of a click on the Cancel-button, which closes the window.'''
    self.quit()

  def create_widgets(self):
    '''Creates the visual elements of the GUI.'''
    # Parameter for width of the label in characters
    w = 40
    # Parameter that limit the number of characters in each line by setting this option to the desired number
    wl = 300
    # Create dictionary from radio_buttons for name and value
    values = {}
    for i in range(len(self.radio_button.elements)):
      values[self.radio_button.elements[i].name] = self.radio_button.elements[i].value
    # Label
    self.l = Label(self, text = self.radio_button.label, font = ("TkDefaultFont",10), anchor = W, bg = 'white',width = w)
    # Declare string variable to hold information on which radio button that is selected
    self.v = StringVar()
    j=0
    for (text,value) in values.items():
      b = Radiobutton(self, text = text, variable = self.v, value = value, wraplength = wl, bg = 'white', font = ("TkDefaultFont",10), justify = LEFT)
      b.grid(row = j+1, column = 0,sticky = W,padx = 12,columnspan=2)
      # Pre-select the button that is defined to be the default
      if self.radio_button.elements[j].default:
        b.select()
      j+=1
    # Create OK and Cancel buttons
    self.okButton = Button(self, text = "OK", command = self.ok_clicked, font = ("TkDefaultFont",10), bg = 'white')
    self.quitButton = Button(self, text = "Cancel", command = self.cancel_clicked, font = ("TkDefaultFont",10), bg = 'white')
    # Place label
    self.l.grid(row = 0,column = 0, padx = 10, pady = 10,columnspan = 2)
    # Place OK and Cancel buttons
    self.okButton.grid(row = len(self.radio_button.elements)+1 , column = 0, padx = 20, pady = 15, ipadx = 10, sticky = E)
    self.quitButton.grid(row = len(self.radio_button.elements)+1, column = 1, padx = 20, pady = 15, sticky = W)

  def get_results(self):
    '''Gives the results of the selection (the selected element and its value).

    Returns:
      Property, str: Returns 2 parameters: element, value
    '''
    for i in range(len(self.radio_button.elements)):
      # The .get() method gets the information on which button that is selected
      if self.v.get() == self.radio_button.elements[i].value:
        # Return the radio button element and the radio button value that is selected
        return (self.radio_button.elements[i], self.radio_button.elements[i].value)

  def ok_clicked(self, event = None):
    '''Handles the event of a click on the OK-button, closing the window.

    Returns:
      bool: True.
    '''
    self.ok = True
    self.quit()
    return self.ok
