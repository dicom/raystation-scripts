'''This file contains a collection of convenience functions for RayStation Case instances.'''

# Import local files:
import beam_set_functions as BSF
import isodose_color_tables as ISODOSES
import region_codes as RC
import structure_set_functions as SSF
import rois as ROIS


def create_plan(case, examination, region_text, initials):
  '''Creates a treatment plan, making sure the plan gets a unique name.
  If the desired plan name exists, (1), (2), (3) etc is added behind the name.

  Args:
    case (PyScriptObject): A RayStation Case instance.
    examination (PyScriptObject): A RayStation Examination instance.
    region_text (str): The name of the treatment plan (typically an anatomical name, e.g. Bladder).
    initials (str): The initials of the treatment planner.

  Returns:
    PyScriptObject: The created treatment plan.
  '''
  name = region_text
  name_conflict = False
  for p in case.TreatmentPlans:
    if p.Name == region_text:
      name_conflict = True
  if name_conflict:
    i = 0
    while True:
      i += 1
      name = region_text + " (" + str(i) + ")"
      name_conflict = False
      for p in case.TreatmentPlans:
        if p.Name == name:
          name_conflict = True
      if name_conflict == False:
        break
  plan = case.AddNewPlan(PlanName = name, ExaminationName = examination.Name, PlannedBy = initials)
  return plan

def determine_patient_position(examination):
  '''Gives the patient position description (e.q. "HeadFirstSupine")
  based on the abbreviation (e.q. "HFS").

  Args:
    examination (PyScriptObject): A RayStation Examination instance.

  Returns:
    str: A patient position description.
  '''
  patient_position = "HeadFirstSupine"
  if examination.PatientPosition == 'FFS':
    patient_position = "FeetFirstSupine"
  elif examination.PatientPosition == 'HFP':
    patient_position = "HeadFirstProne"
  elif examination.PatientPosition == 'FFP':
    patient_position = "FeetFirstProne"
  return patient_position

def is_head_first_supine(examination):
  '''Determines if the Examination's Patient position is "HFS".

  Args:
    examination (PyScriptObject): A RayStation Examination instance.

  Returns:
    bool: True if patient position is "HFS". False if not.
  '''
  if determine_patient_position(examination) == 'HeadFirstSupine':
    return True
  else:
    return False

def load_plan(case, plan):
  '''Loads a treatment plan in the RayStation GUI. This is used when a new plan
  is created by script, in which case it is not automatically loaded in the GUI.

  Args:
    case (PyScriptObject): A RayStation Case instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
  '''
  current_plan = case.QueryPlanInfo(Filter = {'Name': plan.Name})
  case.LoadPlan(PlanInfo = current_plan[0])

def set_isodoses(case, ss, prescription):
  '''Sets isodose lines based on what kind of case/structure set/prescription we have.

  Args:
    case (PyScriptObject): A RayStation Case instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    prescription (Prescription): A Prescription instance.
  '''
  # Configure case isodose settings (relative and prescription dose):
  case.CaseSettings.DoseColorMap.PresentationType = 'Relative'
  case.CaseSettings.DoseColorMap.ReferenceValue = prescription.total_dose*100
  # Apply dose levels based on region and fractionation:
  if prescription.region_code in RC.rectum_codes and prescription.fraction_dose == 2:
    ISODOSES.sib_47_50.apply_to(case)
  elif prescription.region_code in RC.breast_codes and prescription.total_dose == 48:
    ISODOSES.breast_sib_15fx.apply_to(case)
  elif prescription.region_code in RC.prostate_codes:
    if prescription.is_stereotactic():
      ISODOSES.prostate_sbrt.apply_to(case)
    elif prescription.fraction_dose in [2.0, 2.2]:
      if prescription.region_code in RC.prostate_bed_codes:
        if SSF.has_roi_with_shape(ss, ROIS.ctv_56.name):
          ISODOSES.prostate_bed_56_70.apply_to(case)
        else:
          ISODOSES.standard.apply_to(case)
      else:
        if SSF.has_roi_with_shape(ss, ROIS.ctv_56.name):
          ISODOSES.prostate_56_70_77.apply_to(case)
        else:
          ISODOSES.prostate_70_77.apply_to(case)
    elif prescription.nr_fractions == 25:
      if SSF.has_roi_with_shape(ss, ROIS.ctv__50.name):
        ISODOSES.prostate_50_62_5_67_5.apply_to(case)
      else:
        ISODOSES.prostate_62_5_67_5.apply_to(case)
    elif prescription.fraction_dose == 3 and SSF.has_roi_with_shape(ss, ROIS.ctv_57.name):
      ISODOSES.prostate_57_60.apply_to(case)
    else:
      ISODOSES.standard.apply_to(case)
  elif prescription.is_stereotactic():
    ISODOSES.stereotactic.apply_to(case)
  else:
    ISODOSES.standard.apply_to(case)
