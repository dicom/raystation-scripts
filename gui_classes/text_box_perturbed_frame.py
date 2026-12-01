# Import system libraries:
from tkinter import *
from tkinter import messagebox


class TextBoxFrame(Frame):
  '''Handles the setup of a text box GUI, used for entering perturbation in the x, y & z directions.'''

  def __init__(self, root):
    '''Initializes the RadioButtonFrame instance with the relevant parameters.

    Args:
      root (Tk): A Tk root window instance.
    '''
    Frame.__init__(self, root, bg = 'white')
    self.ok = False
    self.create_widgets()
    root.geometry("195x220+1100+500")
    root.title("Perturberte doser")
    root.configure(background = 'white')

  def cancel_clicked(self, event=None):
    '''Handles the event of a click on the Cancel-button, which closes the window.'''
    self.quit()

  def create_widgets(self):
    '''Creates the visual elements of the GUI.'''
    # Create label
    self.l = Label(self, text = "Beregn perturberte doser:", font = ("TkDefaultFont",10), bg = 'white')
    # Set up labels and entries
    self.x = DoubleVar()
    self.x.set(0.5)
    self.x_label = Label(self, text = "+/- x [cm]", width = 10, bg = 'white')
    self.x_entry = Entry(self, textvariable = self.x, width = 10, bg = 'white')
    self.y = DoubleVar()
    self.y.set(0.5)
    self.y_label = Label(self, text = "+/- y [cm]", width = 10, bg = 'white')
    self.y_entry = Entry(self, textvariable = self.y, width = 10, bg = 'white')
    self.z = DoubleVar()
    self.z.set(0.5)
    self.z_label = Label(self, text = "+/- z [cm]", width = 10, bg = 'white')
    self.z_entry = Entry(self, textvariable = self.z, width = 10, bg = 'white')
    self.okButton = Button(self, text = "OK", command = self.ok_clicked, font = ("TkDefaultFont",10), bg = 'white')
    self.quitButton = Button(self, text = "Cancel", command = self.cancel_clicked, font = ("TkDefaultFont",10), bg = 'white')
    # Place the labels and entries
    self.l.grid(row = 0, column = 0, padx = 10, pady = 10, columnspan = 2)
    self.x_label.grid(row = 1, column = 0, padx = 10, pady = 10, sticky = E)
    self.x_entry.grid(row = 1, column = 1, padx = 10, pady = 10)
    self.y_label.grid(row = 2, column = 0, padx = 10, pady = 10)
    self.y_entry.grid(row = 2, column = 1, padx = 10, pady = 10)
    self.z_label.grid(row = 3, column = 0, padx = 10, pady = 10)
    self.z_entry.grid(row = 3, column = 1, padx = 10, pady = 10)
    self.okButton.grid(row = 4, column = 0, padx = 10, pady = 10, ipadx = 10)
    self.quitButton.grid(row = 4, column = 1,padx = 10, pady = 10)
    # Sets focus to this text box
    self.x_entry.focus()

  def get_results(self):
    '''Gives the results of the text boxes as typed in by the user.

    Returns:
      float, float, float: Returns 3 parameters: x, y, z
    '''
    if 0 < float(self.x_entry.get()) < 5 and 0 < float(self.y_entry.get()) < 5 and 0 < float(self.z_entry.get()) < 5:
      x = float(self.x_entry.get())
      y = float(self.y_entry.get())
      z = float(self.z_entry.get())
    else:
      messagebox.showinfo("Ugyldig verdi.","Ugyldig verdi." )
      sys.exit(0)
    return (x, y, z)

  def ok_clicked(self, event=None):
    '''Handles the event of a click on the OK-button, closing the window.

    Returns:
      bool: True.
    '''
    self.ok = True
    self.quit()
    return self.ok
