'''This file contains a collection of convenience functions for RayStation BeamSet instances.'''

# Import system libraries:
import math

# Import local files:
import beam_functions as BF
import colors as COLORS
import general_functions as GF
import objective_functions as OBJF
import region_codes as RC
import roi_functions as ROIF
import rois as ROIS
import structure_set_functions as SSF


def add_prescription(beam_set, prescription):
  '''Adds a prescription to the beam set and sets it as primary if no primary prescription dose reference is defined.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    prescription (Prescription): The prescription to be assigned.
  '''
  if prescription.is_stereotactic():
    # DoseAtVolume:
    beam_set.AddRoiPrescriptionDoseReference(RoiName = prescription.target, PrescriptionType = prescription.type, DoseValue = prescription.total_dose*100, DoseVolume = prescription.volume_percent)
  else:
    # MedianDose:
    beam_set.AddRoiPrescriptionDoseReference(RoiName = prescription.target, PrescriptionType = prescription.type, DoseValue = prescription.total_dose*100)

def create_dual_arcs(beam_set, isocenter, energy='6', gantry_stop_angles=['181', '179'], gantry_start_angles=['179', '181'], collimator_angles=['5', '355'], couch_angles=['0', '0'], iso_index=1, beam_index=1, bolus=None):
  '''Creates dual arc VMAT beams for this beam set.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    isocenter (PyScriptObject): A RayStation Point instance.
    energy (str): A beam energy quality to be used. Defaults to '6'.
    gantry_stop_angles (list[float]): A list of gantry stop angles for the two beams. Defaults to ['181', '179'].
    gantry_start_angles (list[float]): A list of gantry start angles for the two beams. Defaults to ['179', '181'].
    collimator_angles (list[float]): A list of collimator angles for the two beams. Defaults to ['5', '355'].
    couch_angles (list[float]): A list of couch angles for the two beams. Defaults to ['0', '0'].
    iso_index (int): The isocenter index to use for the beams. Defaults to 1.
    beam_index (int): The index to use as the starting beam number. Defaults to 1.
    bolus (PyScriptObject): A RayStation RoiGeometry instance. Defaults to None.
  '''
  beam_set.ClearBeams(RemoveBeams = 'True')
  b1 = beam_set.CreateArcBeam(
    ArcStopGantryAngle = gantry_stop_angles[0],
    ArcRotationDirection = BF.rotation_direction(gantry_start_angles[0], gantry_stop_angles[0]),
    BeamQualityId = energy,
    IsocenterData={ 'Position': { 'x': isocenter.x, 'y': isocenter.y, 'z': isocenter.z }, 'NameOfIsocenterToRef': "Iso"+str(iso_index), 'Name': "Iso"+str(iso_index), 'Color': COLORS.iso },
    Name= 'Arc '+str(beam_index),
    Description = '',
    GantryAngle = gantry_start_angles[0],
    CollimatorAngle = collimator_angles[0],
    CouchPitchAngle = '0',
    CouchRollAngle = '0',
    CouchRotationAngle = couch_angles[0]
  )
  b1.Number = beam_index
  b2 = beam_set.CreateArcBeam(
    ArcStopGantryAngle = gantry_stop_angles[1],
    ArcRotationDirection = BF.rotation_direction(gantry_start_angles[1], gantry_stop_angles[1]),
    BeamQualityId = energy,
    IsocenterData={ 'Position': { 'x': isocenter.x, 'y': isocenter.y, 'z': isocenter.z }, 'NameOfIsocenterToRef': "Iso"+str(iso_index), 'Name': "Iso"+str(iso_index), 'Color': COLORS.iso },
    Name= 'Arc '+str(beam_index+1),
    Description = '',
    GantryAngle = gantry_start_angles[1],
    CollimatorAngle = collimator_angles[1],
    CouchPitchAngle = '0',
    CouchRollAngle = '0',
    CouchRotationAngle = couch_angles[1]
  )
  b2.Number = beam_index + 1
  if bolus:
    for b in [b1, b2]:
      b.SetBolus(BolusName = bolus.OfRoi.Name)
  return [b1, b2]

def create_single_arc(beam_set, isocenter, energy='6', gantry_stop_angle='179', gantry_start_angle='181', collimator_angle='5', couch_angle='0', iso_index = 1, beam_index=1, bolus=None):
  '''Creates a single arc VMAT beam for this beam set.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    isocenter (PyScriptObject): A RayStation Point instance.
    energy (str): A beam energy quality to be used. Defaults to '6'.
    gantry_stop_angle (float): The gantry stop angles to use for the beam. Defaults to '179'.
    gantry_start_angle (float): The gantry start angle to use for the beam. Defaults to '181'.
    collimator_angle (float): The collimator angle to use for the beam. Defaults to '5'.
    couch_angle (float): The couch angle to use for the beam. Defaults to '0'.
    iso_index (int): The isocenter index to use for the beam. Defaults to 1.
    beam_index (int): The index to use as the starting beam number. Defaults to 1.
    bolus (PyScriptObject): A RayStation RoiGeometry instance. Defaults to None.
  '''
  beam_set.ClearBeams(RemoveBeams = 'True')
  b = beam_set.CreateArcBeam(
    ArcStopGantryAngle = gantry_stop_angle,
    ArcRotationDirection = BF.rotation_direction(gantry_start_angle, gantry_stop_angle),
    BeamQualityId = energy,
    IsocenterData={ 'Position': { 'x': isocenter.x, 'y': isocenter.y, 'z': isocenter.z }, 'NameOfIsocenterToRef': "Iso"+str(iso_index), 'Name': "Iso"+str(iso_index), 'Color': COLORS.iso },
    Name= 'Arc '+str(beam_index),
    Description = '',
    GantryAngle = gantry_start_angle,
    CollimatorAngle = collimator_angle,
    CouchPitchAngle = '0',
    CouchRollAngle = '0',
    CouchRotationAngle = couch_angle
  )
  b.Number = beam_index
  if bolus:
    b.SetBolus(BolusName = bolus.OfRoi.Name)
  return b

def create_two_beams(beam_set, isocenter, energy='6', name1='', name2='', gantry_angle1='181', gantry_angle2='179', collimator_angle1='5', collimator_angle2='355', couch_angle1='0', couch_angle2='0', iso_index=1, beam_index=1, bolus=None):
  '''Creates two beams (3D-CRT) for this beam set.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    isocenter (PyScriptObject): A RayStation Point instance.
    name1 (str): The name of the first beam. Defaults to ''.
    name2 (str): The name of the second beam. Defaults to ''.
    energy (str): A beam energy quality to be used. Defaults to '6'.
    gantry_angle1 (float): The gantry angle for the first beam. Defaults to '181'.
    gantry_angle2 (float): The gantry angle for the second beam. Defaults to '179'.
    collimator_angle1 (float): The collimator angle for the first beam. Defaults to '5'.
    collimator_angle2 (float): The collimator angle for the second beam. Defaults to '355'.
    couch_angle1 (float): The couch angle for the first beam. Defaults to '0'.
    couch_angle2 (float): The couch angle for the second beam. Defaults to '0'.
    iso_index (int): The isocenter index to use for the beams. Defaults to 1.
    beam_index (int): The index to use as the starting beam number. Defaults to 1.
    bolus (PyScriptObject): A RayStation RoiGeometry instance. Defaults to None.
  '''
  beam_set.ClearBeams(RemoveBeams = 'True')
  b1 = beam_set.CreatePhotonBeam(
    BeamQualityId = energy,
    IsocenterData={ 'Position': { 'x': isocenter.x, 'y': isocenter.y, 'z': isocenter.z }, 'NameOfIsocenterToRef': "Iso"+str(iso_index), 'Name': "Iso"+str(iso_index), 'Color': COLORS.iso },
    Name= name1,
    Description = '',
    GantryAngle = gantry_angle1,
    CouchRotationAngle = couch_angle1,
    CouchPitchAngle = '0',
    CouchRollAngle = '0',
    CollimatorAngle = collimator_angle1
  )
  b1.Number = beam_index
  b2 = beam_set.CreatePhotonBeam(
    BeamQualityId = energy,
    IsocenterData={ 'Position': { 'x': isocenter.x, 'y': isocenter.y, 'z': isocenter.z }, 'NameOfIsocenterToRef': "Iso"+str(iso_index), 'Name': "Iso"+str(iso_index), 'Color': COLORS.iso },
    Name= name2,
    Description = '',
    GantryAngle = gantry_angle2,
    CouchRotationAngle = couch_angle2,
    CouchPitchAngle = '0',
    CouchRollAngle = '0',
    CollimatorAngle = collimator_angle2
  )
  b2.Number = beam_index + 1
  if bolus:
    for b in [b1, b2]:
      b.SetBolus(BolusName = bolus.OfRoi.Name)

def label(presciption, technique, background_dose=0):
  '''Creates a label based on region code, presciption and technique
  (VMAT or 3D-CRT), encoded in our site-specific format.
  The label is typically used as "DICOM plan label" in RayStation.

  Args:
    presciption (Prescription): A Prescription instance.
    technique (str): A description of the treatment technique used (e.g. "Conformal").
    background_dose (float): The starting dose for this beam set. Defaults to 0.

  Returns:
    str: A beam set label in our particular format (e.g. "343V:0-60:20").
  '''
  if technique == 'Conformal': # 3D-CRT
    t = 'I:' + str(background_dose) + '-'
  else:
    if presciption.is_stereotactic():
      t = 'S:' + str(background_dose) + '-' #Stereotactic
    else:
      t = 'V:' + str(background_dose) + '-' #VMAT
  return str(presciption.region_code) + t + GF.dynamic_round(background_dose + presciption.total_dose) + ':' + str(presciption.nr_fractions)

def label_s(region_code, fraction_dose, nr_fractions):
  '''Creates a label based on region code, fraction dose and nr of fractions.
  This function is used as beam set name for the additional beam sets for
  stereotactic brain with multiple targets.
  The label is typically used as "DICOM plan label" in RayStation.

  Args:
    region_code (int): A region code.
    fraction_dose (float): A fraction dose.
    nr_fractions (int): The number of fractions.

  Returns:
    str: A beam set label in our particular format (e.g. "410S:0-18:1").
  '''
  t = 'S:0-'
  return str(region_code) + t + GF.dynamic_round(fraction_dose*nr_fractions) + ':' + str(nr_fractions)

def set_dose_grid(beam_set, presciption):
  '''Set the beam set dose grid.

  For stereotactic treatments/prostate/partial brain a grid of 0.2 x 0.2 x 0.2 cm^3 is used.
  Otherwise a grid of 0.3 x 0.3 x 0.3 cm^3 is used.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    presciption (Prescription): A Prescription instance.
  '''
  # Default grid size:
  size = 0.3
  if presciption.is_stereotactic() or presciption.region_code in RC.prostate_codes or presciption.region_code in RC.brain_codes:
    size = 0.2
  beam_set.SetDefaultDoseGrid(VoxelSize={'x':size, 'y':size, 'z':size})

def set_monitor_units(beam_set, beam_names, mu):
  '''Sets the monitor units of the beams in a beam set based on a list of names and monitor units.

  Args:
    beam_set (PyScriptObject): A RayStation BeamSet instance.
    beam_names (list[str]): A list of beam names.
    mu (list[float]): A list of beam monitor units.
  '''
  for i in range(len(beam_names)):
    beam_set.Beams[beam_names[i]].BeamMU = mu[i]
