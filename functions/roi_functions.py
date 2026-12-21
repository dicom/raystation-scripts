'''This file contains a collection of convenience functions for RayStation
ROI related tasks.
'''

# Import system libraries:
import math


def roi_vicinity_approximate(roi_geometry1, roi_geometry2, threshold):
  '''Determines if two ROI geometries are closer to each other than the given
  threshold (in cm). This is calculated by determining the center and radius
  of the geometries by approximating them as perfect spheres.

  Args:
    roi_geometry1 (PyScriptObject): A RayStation RoiGeometry instance.
    roi_geometry2 (PyScriptObject): A RayStation RoiGeometry instance.
    threshold (float): A length (in cm).

  Returns:
    bool: True if the two ROI geometries are close to each other.
      False if not.
  '''
  result = False
  if roi_geometry1.HasContours() and roi_geometry2.HasContours():
    center1 = roi_geometry1.GetCenterOfRoi()
    volume1 = roi_geometry1.GetRoiVolume()
    center2 = roi_geometry2.GetCenterOfRoi()
    volume2 = roi_geometry2.GetRoiVolume()
    radius1 = math.pow((volume1 * 3)/ (4*math.pi), 1.0/3.0)
    radius2 = math.pow((volume2 * 3)/ (4*math.pi), 1.0/3.0)
    length = math.sqrt((center1.x - center2.x)**2 +(center1.y - center2.y)**2 +(center1.z - center2.z)**2 )
    max_length = radius1 + radius2 + threshold
    if length < max_length:
      result = True
  return result

def set_organ_type(roi, value):
  '''Sets the OrganType for the given ROI.

  Args:
    roi (PyScriptObject): A RayStation RegionOfInterest instance.
    value (str): The OrganType to be set.
  '''
  try:
    # Change OrganType:
    roi.OrganData.OrganType = value
  except Exception as e:
    if e.__class__.__name__ == 'InvalidOperationException':
      # If ROI is approved and cannot be mutated, ignore the exception and proceed:
      pass
    else:
      raise e
