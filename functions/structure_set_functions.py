'''This file contains a collection of convenience functions for RayStation
StructureSet related tasks.
'''

# Import system libraries:
from __future__ import division
import math
import sys

# Import local files:
import gui_functions as GUIF
import roi as ROI
import rois as ROIS
import patient_model_functions as PMF
import margin as MARGIN
import margins as MARGINS
import def_brain as DEF_BRAIN
import region_codes as RC


def body_roi_name(ss):
  '''Gives the name of the appropriately defined body ROI (having contours),
  which in the case of stereotactic treatment may be "Body", while otherwise
  it is usually "External".

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    str, NoneType: The name of the body/external ROI, or None.
  '''
  if has_roi_with_shape(ss, ROIS.body.name):
    return ROIS.body.name
  elif has_roi_with_shape(ss, ROIS.external.name):
    return ROIS.external.name
  else:
    return None

def bolus(ss):
  '''Gives a bolus ROI geometry (if any) belonging to this structure set.

  Note that if multiple bolus ROI geometries exists, only the first
  instance is returned.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    PyScriptObject, NoneType: The ROIGeometry of the Bolus ROI (if present),
      or None.
  '''
  bolus_rg = None
  for rg in ss.RoiGeometries:
    if rg.OfRoi.Type == 'Bolus':
      bolus_rg = rg
      break
  return bolus_rg

def create_roi_dict(ss):
  '''Creates a dictionary with the names of all defined ROIs (ROIs with contours)
  in the current structure set.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    dict: A dictionary with ROI names as key and True as value.
  '''
  roi_dict = {}
  for i in range(len(ss.RoiGeometries)):
    if ss.RoiGeometries[i].HasContours():
      roi_dict[ss.RoiGeometries[i].OfRoi.Name] = True
  return roi_dict

def determine_energy(ss, target_name):
  '''Determines the energy quality to use (i.e. photons with or without filter)
  based on the size of the target volume.
  Returns the quality name (e.g. '6' or '6 FFF').

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    target_name (str): The name of the target volume.

  Returns:
    str: The name of the chosen energy quality (e.g. "6" or "6 FFF").
  '''
  threshold = 20
  # Establish start values:
  center = ss.RoiGeometries[target_name].GetCenterOfRoi()
  ptv_max_z = center.z #longitudinal direction
  ptv_min_z = center.z
  ptv_max_x = center.x #left - right / medial direction
  ptv_min_x = center.x
  ptv_max_y = center.y # anterior - posterior direction
  ptv_min_y = center.y
  # Iterate targets to find extreme boundary coordinates:
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Type in ['Ptv', 'Ctv'] and roi.HasContours():
      ptv_box = roi.GetBoundingBox()
      ptv_box_max_z = ptv_box[1].z
      ptv_box_min_z = ptv_box[0].z
      ptv_box_max_x = ptv_box[1].x
      ptv_box_min_x = ptv_box[0].x
      ptv_box_max_y = ptv_box[1].y
      ptv_box_min_y = ptv_box[0].y
      if ptv_box_min_z < ptv_min_z:
        ptv_min_z = ptv_box_min_z
      if ptv_box_max_z > ptv_max_z:
        ptv_max_z = ptv_box_max_z
      if ptv_box_min_x < ptv_min_x:
        ptv_min_x = ptv_box_min_x
      if ptv_box_max_x > ptv_max_x:
        ptv_max_x = ptv_box_max_x
      if ptv_box_min_y < ptv_min_y:
        ptv_min_y = ptv_box_min_y
      if ptv_box_max_y > ptv_max_y:
        ptv_max_y = ptv_box_max_y
  dist_z = abs(ptv_max_z - ptv_min_z)
  dist_y = abs(ptv_max_y - ptv_min_y)
  dist_x = abs(ptv_max_x - ptv_min_x)
  if dist_x < threshold and dist_y < threshold and dist_z < threshold:
    energy = "6 FFF"
  else:
    energy = "6"
  return energy

def determine_isocenter(examination, ss, region_code, target_name, external_name, multiple_targets=False):
  '''Determines the isocenter position to be used for the treatment plan.
  If an appropriate ISO-POI is defined, its coordiante will be used.
  If not, a method will be used to determine a proper isocenter,
  or for breast treatments, some special functions will be applied
  based on treatment type (e.q. whole breast or locoregional).

  Args:
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    region_code (int): The region code of the treatment.
    target_name (str): The name of the target ROI.
    external_name (str): The name of the external ROI.
    multiple_targets (bool): An indicator for whether we have multiple targets.
      Deafults to False.

  Returns:
    PyScriptObject: A RayStation Point instance.
  '''
  # Check if there is a POI which is meant to define the isocenter position:
  iso = False
  for p in ss.PoiGeometries:
    # Check if we have a properly named 'ISO' POI:
    if p.OfPoi.Name.upper() in ['ISO']:
      name = p.OfPoi.Name
      # Check if it has a defined geometry:
      if ss.PoiGeometries[name].Point.x != sys.float_info.min:
        isocenter = ss.PoiGeometries[name].Point
        iso = True
  # If no ISO POI was found, we need to determine the isocenter coordinates:
  if iso == False:
    if region_code in RC.breast_codes:
      # Breast treatment:
      isocenter = find_isocenter_vmat_breast(ss, target_name, region_code)
    else:
      # All other cases:
      isocenter = find_isocenter(examination, ss, target_name, external_name, multiple_targets=multiple_targets)
  return isocenter

def determine_nr_of_indexed_ptvs(ss):
  '''Determines the number of targets by analyzing indexed PTVs
  (for example used for stereotactic brain with multiple targets).

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    int: The determined number of targets.
  '''
  nr_targets = 1
  if has_roi_with_shape(ss, ROIS.ptv2.name):
    nr_targets += 1
    if has_roi_with_shape(ss, ROIS.ptv3.name):
      nr_targets += 1
      if has_roi_with_shape(ss, ROIS.ptv4.name):
        nr_targets += 1
  return nr_targets

def determine_target(ss, roi_dict, prescription):
  '''Determines the name of the prescription target.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_dict (dict): A ROI dictionary.
    prescription (Prescription): A Prescription instance.

  Returns:
    str: The name of the determined target.
  '''
  target = None
  # Round prescription dose:
  if prescription.total_dose == 67.5:
    # Keep one decimal:
    total_dose = str(round(prescription.total_dose, 1))
  else:
    total_dose = str(round(prescription.total_dose))
  expected_targets = [ROIS.ctv.name, ROIS.ctv_p.name, 'CTV_'+ total_dose, ROIS.ictv.name, ROIS.ctv1.name, ROIS.ctv_sb.name, ROIS.ctv2.name, ROIS.ctv3.name]
  # SRT/SBRT (where PTV is prescription target, instead of CTV for conventional treatment):
  if prescription.is_stereotactic():
    if has_roi(ss, 'PTV_36.25'):
      # Prostate SBRT:
      expected_targets.insert(0, 'PTV_36.25')
    elif determine_nr_of_indexed_ptvs(ss) > 1:
      expected_targets.insert(0, ROIS.ptv1.name)
    else:
      expected_targets.insert(0, ROIS.ptv.name)
  # Pick the first ROI among the expected targets that gives a match in the given ROI dictionary:
  for i in range(len(expected_targets)):
    if roi_dict.get(expected_targets[i]):
      target = expected_targets[i]
      break
  # Return the determined target (or fail gracefully with a dialogue window):
  if target:
    return target
  else:
    GUIF.handle_missing_target(expected_targets, list(roi_dict.keys()))

def find_isocenter(examination, ss, target_name, external_name, multiple_targets=False):
  '''Determines the isocenter based on the CTV geometry, and if it does not
  exist, either PTV, External or Body.

  Args:
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    target_name (str): The name of the target ROI.
    external_name (str): The name of the external ROI.
    multiple_targets (bool): An indicator for whether we have multiple targets.
      Deafults to False.

  Returns:
    PyScriptObject: A RayStation Point instance.
  '''
  # Find center of target:
  if has_named_roi_with_contours(ss, target_name):
    center = ss.RoiGeometries[target_name].GetCenterOfRoi()
  # Determine x and y coordinate:
  patient_center_y = roi_center_y(ss, external_name)
  patient_center_x = roi_center_x(ss, external_name)
  # Patient should always be somewhat centered on the couch. A big offset in x value may be false (e.g. superman position).
  if abs(patient_center_x) > 5:
    patient_center_x = 0
  # Determine z coordinate for multiple targets:
  if multiple_targets:
    ptv_max_z = center.z #longitudinal direction
    ptv_min_z = center.z
    ptv_max_x = center.x #left - right / medial direction
    ptv_min_x = center.x
    ptv_max_y = center.y # anterior - posterior direction
    ptv_min_y = center.y
    # Iterate targets to find extreme boundary coordinates:
    for roi in ss.RoiGeometries:
      if roi.OfRoi.Type in ['Ptv', 'Ctv'] and roi.HasContours():
        ptv_box = roi.GetBoundingBox()
        ptv_box_max_z = ptv_box[1].z
        ptv_box_min_z = ptv_box[0].z
        ptv_box_max_x = ptv_box[1].x
        ptv_box_min_x = ptv_box[0].x
        ptv_box_max_y = ptv_box[1].y
        ptv_box_min_y = ptv_box[0].y
        if ptv_box_min_z < ptv_min_z:
          ptv_min_z = ptv_box_min_z
        if ptv_box_max_z > ptv_max_z:
          ptv_max_z = ptv_box_max_z
        if ptv_box_min_x < ptv_min_x:
          ptv_min_x = ptv_box_min_x
        if ptv_box_max_x > ptv_max_x:
          ptv_max_x = ptv_box_max_x
        if ptv_box_min_y < ptv_min_y:
          ptv_min_y = ptv_box_min_y
        if ptv_box_max_y > ptv_max_y:
          ptv_max_y = ptv_box_max_y
    middle_point_z = abs(ptv_max_z-ptv_min_z)/2
    middle_point_x = abs(ptv_max_x-ptv_min_x)/2
    middle_point_y = abs(ptv_max_y-ptv_min_y)/2
    center.x = ptv_min_x + middle_point_x
    center.y = ptv_min_y + middle_point_y
    center.z = ptv_min_z + middle_point_z
  # Difference between isocenter and patient center:
  dx = center.x - patient_center_x
  dy = center.y - patient_center_y
  length = math.sqrt((dx)**2 +(dy)**2)
  max_length = 12
  if length > max_length:
    dx1 = max_length * dx/length
    dy1 = max_length *dy/length
    center.x = dx1 + patient_center_x
    center.y = dy1 + patient_center_y
  return center

def find_isocenter_vmat_breast(ss, target_name, region_code):
  '''Determines the isocenter for VMAT breast.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    target_name (str): The name of the target ROI.
    region_code (int): The region code of the treatment.

  Returns:
    PyScriptObject: A RayStation Point instance.
  '''
  # Find the center of the target ROI:
  if has_named_roi_with_contours(ss, target_name):
    isocenter = ss.RoiGeometries[target_name].GetCenterOfRoi()
    # Determine the center x and y coordinate of the patient external contour:
    patient_center_x = roi_center_x(ss, ROIS.external.name)
    patient_center_y = roi_center_y(ss, ROIS.external.name)
    # For bilateral breast cases, center the isocenter (laterally) according to the patient insead of the target volume:
    if region_code in RC.breast_bilateral_codes:
      isocenter.x = patient_center_x
    # Determine the length from the isocenter to the patient center (in the axial plane):
    length = math.sqrt((isocenter.x - patient_center_x)**2 +(isocenter.y - patient_center_y)**2)
    # Define the max tolerated length:
    max_length = 9
    # If max length is violated, we must reduce the length to the isocenter position:
    if length > max_length:
      # Existing delta between isocenter and patient center:
      delta_x = isocenter.x - patient_center_x
      delta_y = isocenter.y - patient_center_y
      # New (reduced) delta between isocenter and patient center:
      delta_x1 = delta_x * max_length / length
      delta_y1 = delta_y * max_length / length
      # New isocenter positions when applying the reduced delta:
      isocenter.x = patient_center_x + delta_x1
      isocenter.y = patient_center_y + delta_y1
    return isocenter

def has_named_roi_with_contours(ss, name):
  '''Checks if a structure set has a matching ROI geometry with a contour.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    name (str): The name of a ROI.

  Returns:
    bool: True if a matching ROI geometry with contours exists. False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Name == name and roi.HasContours():
      match = True
      break
  return match

def has_roi(ss, name):
  '''Checks if a structure set has a matching ROI.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    name (str): The name of a ROI.

  Returns:
    bool: True if a matching ROI exists. False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Name == name:
      match = True
      break
  return match

def has_roi_with_contours(ss):
  '''Checks if a structure set has any ROI geometry with a contour.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    bool: True if any ROI geometry with contours exists. False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.HasContours():
      match = True
      break
  return match

def has_roi_with_shape(ss, name):
  '''Checks if a structure set has a matching ROI geometry with a primary shape.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    name (str): The name of a ROI.

  Returns:
    bool: True if a matching ROI geometry with primary shape exists.
      False if not.
  '''
  match = False
  for roi in ss.RoiGeometries:
    if roi.OfRoi.Name == name and roi.PrimaryShape:
      match = True
      break
  return match

def is_approved_roi_structure(ss, roi_name):
  '''Checks if a specified ROI is approved in this structure set.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of a ROI.

  Returns:
    bool: True if a matching ROI geometry with contours exists. False if not.
  '''
  match = False
  for sub_ss in ss.SubStructureSets:
    if sub_ss.Review:
      if sub_ss.Review.ApprovalStatus == 'Approved':
        try:
          if roi_name in sub_ss.RoiStructures:
            match = True
        except:
          pass
  return match

def partial_brain_conflict_oars(ss):
  '''Determines if the volume of PTV that overlaps with OARs is less than a
  given threshold.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    bool: True PTV is determined to overlap OARs. False if not.
  '''
  threshold = 3
  if has_named_roi_with_contours(ss, ROIS.ptv_and_oars.name):
    if ss.RoiGeometries[ROIS.ptv.name].GetRoiVolume() - ss.RoiGeometries[ROIS.ptv_and_oars.name].GetRoiVolume() < threshold:
      return True
    else:
      return False

def rg(ss, roi_name):
  '''Gives a ROI geometry matching the given ROI name in the given structure set.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of a ROI.

  Returns:
    PyScriptObject: A matching ROI geometry.
  '''
  for rg in ss.RoiGeometries:
    if rg.OfRoi.Name == roi_name:
      return rg

def roi_center_x(ss, roi_name):
  '''Finds the center point of the ROI in the x axis.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of a ROI.

  Returns:
    float: An X coordinate.
  '''
  roi_box = ss.RoiGeometries[roi_name].GetBoundingBox()
  roi_x_middle = (roi_box[1].x-roi_box[0].x)/2
  roi_x = roi_box[0].x + roi_x_middle
  return roi_x

def roi_center_y(ss, roi_name):
  '''Finds the center point of the ROI in the y axis.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of a ROI.

  Returns:
    float: A Y coordinate.
  '''
  roi_box = ss.RoiGeometries[roi_name].GetBoundingBox()
  roi_y_middle = (roi_box[1].y-roi_box[0].y)/2
  roi_y = roi_box[0].y + roi_y_middle
  return roi_y

def roi_center_z(ss, roi_name):
  '''Finds the center point of the ROI in the z axis.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): The name of a ROI.

  Returns:
    float: A Z coordinate.
  '''
  roi_box = ss.RoiGeometries[roi_name].GetBoundingBox()
  roi_z_middle = (roi_box[1].z-roi_box[0].z)/2
  roi_z = roi_box[0].z + roi_z_middle
  return roi_z

def roi_overlap(pm, examination, ss, roi1, roi2, threshold):
  '''Checks if there is an overlap between the two given ROI objects.
  Note that these are our own ROI objects (not RayStation ROI objects).
  (This check is achieved by temporarily creating a ROI in the patient model)

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi1 (ROI): The ROI which makes up source A.
    roi2 (ROI): The ROI which makes up source B.
    threshold (float): The threshold volume (in cm^3) for which to say we
      have a meaningful overlap.

  Returns:
    bool: True if an overlap is determined. False if not.
  '''
  subtraction = ROI.ROIAlgebra(roi1.name + '-' + roi2.name, 'Undefined', 'Black', sourcesA = [roi1], sourcesB = [roi2], operator = 'Subtraction')
  # In the rare case that this ROI already exists, delete it (to avoid a crash):
  PMF.delete_roi(pm, subtraction.name)
  PMF.create_algebra_roi(pm, examination, ss, subtraction)
  # Is overlapping volume less than threshold?
  overlap = False
  if ss.RoiGeometries[roi1.name].HasContours() and ss.RoiGeometries[subtraction.name].HasContours():
    if ss.RoiGeometries[roi1.name].GetRoiVolume() - ss.RoiGeometries[subtraction.name].GetRoiVolume() > threshold:
      overlap = True
  PMF.delete_roi(pm, subtraction.name)
  return overlap
