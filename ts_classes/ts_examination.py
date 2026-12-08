# Import system libraries:
import sys

# Import RayStation packages:
from connect import *

# Import local files:
import test_p as TEST


class TSExamination(object):
  '''This class contains tests for the RayStation Examination object.'''

  def __init__(self, examination, ts_case=None):
    '''Initializes the Examination test suite with the relevant RayStation instance.

    Args:
      examination (PyScriptObject): The RayStation Examination instance.
      ts_case (TSCase): The parent case test suite instance.
    '''
    # RayStation object:
    self.examination = examination
    # Related test suite objects:
    self.ts_case = ts_case
    if ts_case:
      ts_case.ts_examinations.append(self)
      self.parent_param = ts_case.param
    else:
      self.parent_param = None
    # Parameters:
    self.param = TEST.Parameter('Examination', self.examination.Name, self.parent_param) # (examination parameter)

  def overlap_in_merged_reconstruction_test(self):
    '''Tests if there are overlaps in merged examinations. These are examinations where
    parts of the scans are reconstructed with different slice thickness,
    e.g. a central part with 1 mm slices, and superior/inferior parts with 3 mm slice thickness.
    '''
    t = TEST.Test("Hvis CT-serier er rekonstruert med merge-funksjon, er det viktig at seriene ikke overlapper hverandre og gir tilfeller av unormalt korte snitt-avstander.", None, self.param)
    # Iterate slice positions and collect gaps:
    gaps = {}
    i = 0
    previous = None
    for sp in self.examination.Series[0].ImageStack.SlicePositions:
      if i == 0:
        previous = sp
      else:
        gap = round(sp - previous, 2)
        # Register gap:
        if gap in gaps:
          gaps[gap].append(sp)
        else:
          gaps[gap] = [sp]
        previous = sp
      i += 1
    # Parameters for storing the result:
    small_slice_gap = None
    small_slice_gap_positions = []
    # We only have a potential problem if there is more than one gap size present:
    if len(gaps) > 1:
      # Are there any worrying properties in the distribution of slice positions?
      for gap in gaps:
        if gap < 0.1:
          small_slice_gap = gap
          small_slice_gap_positions.extend(gaps[gap])
    # Handle the result:
    if small_slice_gap is not None:
      return t.fail("Liten snitt-avstand: " + str(small_slice_gap) + " mm (i snitt-posisjon: " + str(small_slice_gap_positions) + ")")
    else:
      return t.succeed()
