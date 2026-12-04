'''This file contains a collection of convenience functions for RayStation Beam instances.'''


def rotation_direction(start, stop):
  '''Gives rotation direction based on gantry start and stop angles.

  Note that the Beam object in RayStation includes an arc rotation direction parameter,
  so this function is typically used before a Beam instance is created.

  Returns:
    str: Either 'CounterClockwise' or 'Clockwise'.
  '''
  rotation = 'Clockwise'
  # We need to have to separate tests for gantry stop angles above or below 180 degrees:
  if float(stop) >= 180:
    if not 180 < float(start) < float(stop):
      rotation = 'CounterClockwise'
  else: # stop < 180
    if float(stop) < float(start) < 180:
      rotation = 'CounterClockwise'
  return rotation

def set_up_treat_or_protect(beam, roi_name, margin):
  '''Sets up treat or protect for a given beam (with uniform margins).
  Treat or protect is automatically selected based on organ type (e.g. target or OAR).

  Args:
    beam (PyScriptObject): A RayStation Beam instance.
    roi_name (str): The name of the ROI to assign treat or protect.
    margin (float): The margin in cm (used uniformly for all directions).
  '''
  assert isinstance(roi_name, str), "roi_name is not a string: %r" % roi_name
  assert isinstance(margin, (float, int)), "margin is not a float or integer: %r" % margin
  beam.SetTreatOrProtectRoi(RoiName = roi_name, TopMargin = margin, BottomMargin = margin, LeftMargin = margin, RightMargin = margin)

def set_up_treat_or_protect_with_individual_margins(beam, roi_name, top_margin, bottom_margin, left_margin, right_margin):
  '''Sets up treat or protect for a given beam.
  Treat or protect is automatically selected based on organ type (e.g. target or OAR).

  Args:
    beam (PyScriptObject): A RayStation Beam instance.
    roi_name (str): The name of the ROI to assign treat or protect.
    top_margin (float): The top margin in cm.
    bottom_margin (float): The bottom margin in cm.
    left_margin (float): The left margin in cm.
    right_margin (float): The right margin in cm.
  '''
  assert isinstance(roi_name, str), "roi_name is not a string: %r" % roi_name
  assert isinstance(top_margin, (float, int)), "top_margin is not a float or integer: %r" % top_margin
  assert isinstance(bottom_margin, (float, int)), "bottom_margin is not a float or integer: %r" % bottom_margin
  assert isinstance(left_margin, (float, int)), "left_margin is not a float or integer: %r" % left_margin
  assert isinstance(right_margin, (float, int)), "right_margin is not a float or integer: %r" % right_margin
  beam.SetTreatOrProtectRoi(RoiName = roi_name, TopMargin = top_margin, BottomMargin = bottom_margin, LeftMargin = left_margin, RightMargin = right_margin)
