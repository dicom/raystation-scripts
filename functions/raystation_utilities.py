'''A collection of convenience functions for dealing with the RayStation scripting interface.'''


def accumulated_label_dose(plan, beam_set, label):
  '''Gives the accumulated "typed" (i.e. from beam set label) dose of a
  beam_set (i.e. different from the directly typed dose for beam sets which
  use background dose). This function works recursively in cases of
  background beam set.

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    label (BeamSetLabel): A BeamSetLabel instance.

  Returns:
    float: The background prescription dose.
  '''
  dose = 0
  if label.valid:
    # Get the "plan optimization" corresponding to this beam set (in order to see if background dose has been used):
    beam_set_opt = plan_optimization(plan, beam_set)
    dose = label.dose
    bg_beam_set = background_beam_set(plan, beam_set)
    if bg_beam_set:
      dose += accumulated_label_dose(plan, bg_beam_set, label)
  return dose

def background_beam_set(plan, beam_set):
  '''Gives the beam set (if any) which the given beam set depends on
  (with background dose).

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    beam_set (PyScriptObject): A RayStation BeamSet instance.

  Returns:
    PyScriptObject: The background beam set.
  '''
  bg_beam_set = None
  beam_set_opt = plan_optimization(plan, beam_set)
  if beam_set_opt.PreTreatment:
    ref_beam_set = beam_set_opt.PreTreatment.AutoScaleManagers[0].ForRadiationSet
    if ref_beam_set.Number != beam_set_opt.OptimizedBeamSets[0].Number:
      bg_beam_set = ref_beam_set
  return bg_beam_set

def background_prescription_dose(plan, beam_set):
  '''Gives the prescription dose (if any) that is contributed from beam sets
  that this beam set is depending on (through the background dose selection).
  E.g. for a 0-46 beam set, depending on a 46-50 beam set, this will return 4.

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    beam_set (PyScriptObject): A RayStation BeamSet instance.

  Returns:
    float: The background prescription dose.
  '''
  dose = 0
  bg_bs = background_beam_set(plan, beam_set)
  if bg_bs and bg_bs.Prescription.PrimaryPrescriptionDoseReference:
    dose = prescription_dose(bg_bs) + background_prescription_dose(plan, bg_bs)
  return dose

def beam_settings(plan, beam_set, beam):
  '''Gives the optimization BeamSettings that corresponds to the given beam, beam set and plan.

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    beam (PyScriptObject): A RayStation Beam instance.

  Returns:
    PyScriptObject: A list of the choices made.
  '''
  po = plan_optimization(plan, beam_set)
  if po:
     for setup_setting in po.OptimizationParameters.TreatmentSetupSettings:
      for beam_setting in setup_setting.BeamSettings:
        if beam_setting.ForBeam.Number == beam.Number:
          return beam_setting

def body_roi_name(ss):
  '''Gives the name of the ROI geometry which corresponds anatomically to body. For
  stereotactic treatment this is usually "Body", while otherwise it is "External".

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    str: The name of the anatomical body ROI
      (or None if no exterbal contour exists).
  '''
  if has_roi_with_shape(ss, 'Body'):
    return 'Body'
  elif has_roi_with_shape(ss, 'External'):
    return 'External'
  else:
    return None

def check_mlc_corners(segment):
  '''Checks whether a given segment has any leaf positions which violate the
  corner boundaries on an Elekta Agility MLC.
  Returns True if violation exists, False if not.

  Args:
    segment (PyScriptObject): A RayStation Segment instance.

  Returns:
    bool: True if a violation is present
      (and False if not).
  '''
  violated = False
  if len(segment.LeafPositions) != 2:
    raise "Unexpected number of leaf positions for segment. Expected 2, got" + str(segment.LeafPositions.Length)
  else:
    if len(segment.LeafPositions[0])== 80:
      # Agility/Versa HD:
      limits = [20.0 for i in range(80)]
      limits[0] = limits[79] = 16.1
      limits[1] = limits[78] = 16.7
      limits[2] = limits[77] = 17.3
      limits[3] = limits[76] = 17.8
      limits[4] = limits[75] = 18.3
      limits[5] = limits[74] = 18.8
      limits[6] = limits[73] = 19.2
      limits[7] = limits[72] = 19.7
      messagebox.showinfo("", "1")
    elif len(segment.LeafPositions[0])== 40:
      # Synergy:
      limits = [20.0 for i in range(40)]
      limits[0] = limits[39] = 16.4
      limits[1] = limits[38] = 17.5
      limits[2] = limits[37] = 18.4
      limits[3] = limits[36] = 19.5
    else:
      raise "Unexpected number of leaves for segment. Expected 40 or 80, got" + str(segment.LeafPositions[0].Length)
    # Iterate leaf positions and check against limits:
    for i in range(len(limits)):
      if segment.LeafPositions[0][i] < -limits[i]:
        violated = True
      if segment.LeafPositions[1][i] > limits[i]:
        violated = True
  return violated

def differential_prescription_dose(plan, beam_set):
  '''Gives the differential prescription dose, in Gy.

  Note that for beam sets with background dose, this function will return the
  prescription dose used in practice for the plan optimization. E.g. for a
  0-46 plan (depending on a 46-50 plan), it will give 46 Gy, instead of 50 Gy
  as the prescription_dose() function would.

  For non-background dose beam sets, the result is equal to the
  prescription_dose() function.

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    beam_set (PyScriptObject): A RayStation BeamSet instance.

  Returns:
    float: The differential prescription dose.
  '''
  return prescription_dose(beam_set) - background_prescription_dose(plan, beam_set)

def equal_points(p1, p2):
  '''Checks whether two points (e.g. isocenter points) are equal or not.

  Note that the coordinates are checked with a precision of 2 decimals.

  Args:
    p1 (PyScriptObject): A RayStation Point instance.
    p2 (PyScriptObject): A RayStation Point instance.

  Returns:
    bool: True if point coordinates are equal. False if not.
  '''
  if round(p1.x, 2) == round(p2.x, 2) and round(p1.y, 2) == round(p2.y, 2) and round(p1.z, 2) == round(p2.z, 2):
    return True
  else:
    return False

def f(str_or_none):
  '''Gives the length of a PyScriptObjectCollection.

  Args:
    str_or_none (str, NoneType): A string, or none.

  Returns:
    str: The original string, or an empty string.
  '''
  if str:
    return str
  else:
    return ''

def fraction_dose(beam_set):
  '''Gives the fraction dose, in Gy.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.

  Returns:
    float: The fraction dose.
  '''
  if beam_set.Prescription.PrimaryPrescriptionDoseReference:
    return (beam_set.Prescription.PrimaryPrescriptionDoseReference.DoseValue / 100.0) / beam_set.FractionationPattern.NumberOfFractions
  else:
    return 0

def gy(dose):
  '''Gives the dose in Gy.

  Args:
    dose (float): A dose in cGy.

  Returns:
    float: The dose in Gy.
  '''
  return dose / 100

def has_roi_with_shape(ss, name):
  '''Checks if the structure set contains a ROI with a defined volume matching the given name.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    name (str): A ROI name.

  Returns:
    bool: True if a ROI with shape matching the given name exists in the structure set.
      False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Name == name and roi.PrimaryShape:
      match = True
  return match

def plan_optimization(plan, beam_set):
  '''Gives the PlanOptimization which corresponds to the given Plan and BeamSet.

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    beam_set (PyScriptObject): A RayStation BeamSet instance.

  Returns:
    PyScriptObject: The matching RayStation PlanOptimization instance.
  '''
  for plan_opt in plan.PlanOptimizations:
    for opt_beam_set in plan_opt.OptimizedBeamSets:
      if opt_beam_set.Number == beam_set.Number:
        return plan_opt

# Gives the arc rotation required in practice to go from the one angle to the next.
# This is valid for both collimator and gantry angles.
def practical_angle_delta(first, second):
  a1 = proper_angle(first)
  a2 = proper_angle(second)
  if a1 >= 0 and a1 < 180:
    a1 = 360 + a1
  if a2 >= 0 and a2 < 180:
    a2 = 360 + a2
  return abs(a1 - a2)

def prescription_dose(beam_set):
  '''Gives the prescription dose, in Gy.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.

  Returns:
    float: The primary prescription dose.
  '''
  if beam_set.Prescription.PrimaryPrescriptionDoseReference:
    return beam_set.Prescription.PrimaryPrescriptionDoseReference.DoseValue / 100.0

def proper_angle(value):
  '''Gives the proper angle (e.g. collimator or gantry) in the way presented by the TPS.
  I.e, for a value of 0-360, the paramater is returned unchanged.
  For values above 360, 360 is subtracted recursively until the value is below 360.
  For values below 0, 360 is added recursively until the value is above 0.

  Args:
    value (float): An angle.

  Returns:
    float: An angle in the interval 0-360.
  '''
  if value > 360:
    return proper_angle(value - 360)
  elif value < 0:
    return proper_angle(value + 360)
  else:
    return value

def roi_center_x(ss, roi_name):
  '''Finds the center coordinate in the x direction.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of the ROI.

  Returns:
    float: A coordinate representing the center of the ROI in the x direction.
  '''
  roi_box = ss.RoiGeometries[roi_name].GetBoundingBox()
  roi_x_middle = (roi_box[1].x-roi_box[0].x)/2
  roi_x = roi_box[0].x + roi_x_middle
  return roi_x

def roi_center_y(ss, roi_name):
  '''Finds the center coordinate in the y direction.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of the ROI.

  Returns:
    float: A coordinate representing the center of the ROI in the x direction.
  '''
  roi_box = ss.RoiGeometries[roi_name].GetBoundingBox()
  roi_y_middle = (roi_box[1].y-roi_box[0].y)/2
  roi_y = roi_box[0].y + roi_y_middle
  return roi_y

def roi_name(ss, name):
  '''Returns true if a ROI geometry with the given name exists in the structure set.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    name (str): The name of the ROI.

  Returns:
    bool: True if a matching ROI geometry exists, and False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Name == name and roi.PrimaryShape:
      match = True
  return match

def roi_type(ss, type):
  '''Returns true if a ROI geometry with the given type exists in the structure set.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    name (str): The name of the ROI.

  Returns:
    bool: True if a matching ROI geometry exists, and False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Type == type and roi.PrimaryShape:
      match = True
  return match

def soc_length(collection):
  '''Gives the length of a PyScriptObjectCollection.

  FIXME: In earlier versions it may have been the case that this script collection
  didnt respond to the len() method, but it seems to work now, so this
  function may not be needed anymore.

  Args:
    collection (PyScriptObjectCollection): A RayStation StructureSet instance.

  Returns:
    int: The length of the collection.
  '''
  nr = 0
  for items in collection:
    nr += 1
  return nr

def ss_poi_geometry(beam_set, poi):
  '''Gets the strucutre set PoiGeometry which corresponds to the given
  PointOfInterest (in a given beam set).

  Note that this assumes the presence of a FractionDose instance.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    poi (PyScriptObject): A RayStation PointOfInterest instance.

  Returns:
    PyScriptObject: The corresponding PoiGeometry.
  '''
  for p in beam_set.FractionDose.OnDensity.OutlineSource.PoiGeometries:
    if p.OfPoi == poi:
      return p

def ss_roi_geometry(beam_set, roi):
  '''Gets the strucutre set RoiGeometry which corresponds to the given
  RegionOfInterest (in a given beam set).

  Note that this assumes the presence of a FractionDose instance.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    roi (PyScriptObject): A RayStation PointOfInterest instance.

  Returns:
    PyScriptObject: The corresponding RoiGeometry.
  '''
  if beam_set.FractionDose.OnDensity: # (For e.g. imported plans, OnDensity may be missing)
    for r in beam_set.FractionDose.OnDensity.OutlineGeometry:
      if r.OfRoi.Name == roi:
        return r
