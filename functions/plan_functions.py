'''This file contains a collection of convenience functions for RayStation TreatmentPlan instances.'''

# Import system libraries:
import clr, sys

# Import local files:
import clinical_goals
import beam_set_functions as BSF
import beams as BEAMS
import case_functions as CF
import gui_functions as GUIF
import objectives
import prescription as PRES
import structure_set_functions as SSF


def create_additional_palliative_beamsets_prescriptions_and_beams(plan, examination, ss, region_codes, prescription, external_name, energy_name, nr_existing_beams=1, isocenter=False):
  '''Creates additional palliative beam sets (for multiple target treatments).

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    region_codes (list[int]): The region codes for these additional beam sets.
    prescription (Prescription): A Prescription to be used for the additional beam sets.
    external_name (str): The name of the external ROI.
    energy_name (str): The name of the energy quality to be used.
    nr_existing_beams (int): The number of existing beams (in existing beam sets).
      Defaults to 1.
    isocenter (PyScriptObject): A RayStation Point instance (optional).
      Defaults to False.

  Returns:
    list[PyScriptObject], list[Prescription]: A list of RayStation BeamSet
      instances and a list of Prescription instances.
  '''
  nr_targets = SSF.determine_nr_of_indexed_ptvs(ss)
  common_isocenter = False
  if isocenter:
    common_isocenter = True
  i = 1
  beam_sets = []
  prescriptions = []
  if nr_targets > 1:
    for r in region_codes:
      region_code = int(r)
      # Create a prescription for this region code (using the same dose/fractions as in the original prescription):
      p = PRES.create_prescription(prescription.total_dose, prescription.nr_fractions, region_code, ss)
      p.target = 'CTV' + str(i+1)
      # Determine the point which will be our isocenter:
      if not isocenter:
        if SSF.has_named_roi_with_contours(ss, 'PTV' + str(i+1)):
          isocenter = SSF.determine_isocenter(examination, ss, region_code, 'PTV' + str(i+1), external_name)
          energy_name = SSF.determine_energy_single_target(ss, 'PTV'+str(i+1))
        else:
          GUIF.handle_missing_ptv()
      # Set up beam set and prescription:
      beam_set = plan.AddNewBeamSet(
        Name=BSF.label(p, 'VMAT'),
        ExaminationName=examination.Name,
        MachineName= "ALVersa",
        Modality='Photons',
        TreatmentTechnique='VMAT',
        PatientPosition=CF.determine_patient_position(examination),
        NumberOfFractions=p.nr_fractions
      )
      beam_sets.append(beam_set)
      prescriptions.append(p)
      BSF.add_prescription(beam_set, p)
      # Setup beams or arcs
      nr_beams = BEAMS.setup_beams(ss, examination, beam_set, isocenter, p, 'VMAT', energy_name, iso_index=str(i+1), beam_index=nr_existing_beams+1)
      nr_existing_beams = nr_existing_beams + nr_beams
      if not common_isocenter:
        isocenter=False
      i += 1
  return beam_sets, prescriptions

def create_additional_stereotactic_beamsets_prescriptions_and_beams(plan, examination, ss, additional_region_codes, prescription, external_name, energy_name, nr_existing_beams=1):
  '''Creates additional stereotactic beam sets (for multiple target treatments).

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    additional_region_codes (list[int]): The region codes for these additional beam sets.
    prescription (Prescription): A Prescription to be used for the additional beam sets.
    external_name (str): The name of the external ROI.
    energy_name (str): The name of the energy quality to be used.
    nr_existing_beams (int): The number of existing beams (in existing beam sets).
      Defaults to 1.

  Returns:
    list[PyScriptObject], list[Prescription]: A list of RayStation BeamSet
      instances and a list of Prescription instances.
  '''
  nr_targets = SSF.determine_nr_of_indexed_ptvs(ss)
  i = 1
  beam_sets = []
  prescriptions = []
  if nr_targets > 1:
    for r in additional_region_codes:
      region_code = int(r)
      # Create the prescription object:
      p = PRES.create_prescription(prescription.total_dose, prescription.nr_fractions, region_code, ss)
      p.target = 'PTV' + str(i+1)
      # Create beam set:
      beam_set = plan.AddNewBeamSet(
        Name=BSF.label_s(region_code, p.fraction_dose, p.nr_fractions),
        ExaminationName=examination.Name,
        MachineName= "ALVersa",
        Modality='Photons',
        TreatmentTechnique='VMAT',
        PatientPosition='HeadFirstSupine',
        NumberOfFractions=p.nr_fractions
      )
      beam_sets.append(beam_set)
      prescriptions.append(p)
      BSF.add_prescription(beam_set, p)
      # Determine the point which will be our isocenter:
      isocenter = SSF.determine_isocenter(examination, ss, region_code, p.target, external_name)
      # Setup beams or arcs
      nr_beams = BEAMS.setup_beams(ss, examination, beam_set, isocenter, p, 'VMAT', energy_name, iso_index=str(i+1), beam_index=nr_existing_beams+1)
      nr_existing_beams += nr_beams
      i += 1
  return beam_sets, prescriptions

def create_beam_set(plan, name, examination, treatment_technique, nr_fractions, modality='Photons', patient_position="HeadFirstSupine"):
  '''Creates a beam set.

  Note that if multiple beam sets are to me made, this function is used to
  create the first beam set.

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    name (str): The name of the beam set.
    examination (PyScriptObject): A RayStation Examination instance.
    treatment_technique (str): The treatment technique to be used (e.g. "Conformal").
      Defaults to "VMAT".
    nr_fractions (int): The number of fractions.
    modality (str): The modality of the treatment (e.g. "Electrons").
      Defaults to "Photons".
    patient_position (str): The patient position.
      Defaults to "HeadFirstSupine".

  Returns:
    PyScriptObject: The RayStation BeamSet instance.
  '''
  beam_set = plan.AddNewBeamSet(
    Name=name,
    ExaminationName=examination.Name,
    MachineName="ALVersa",
    Modality=modality,
    TreatmentTechnique=treatment_technique,
    PatientPosition=CF.determine_patient_position(examination),
    NumberOfFractions=nr_fractions
  )
  return beam_set

def first_available_beam_number(plan):
  '''Determines the first available beam number for the given treatment plan
  (which is the highest existing beam number + 1).

  Args:
    plan (PyScriptObject): A RayStation TreatmentPlan instance.

  Returns:
    int: The first available beam number (1-n).
  '''
  highest_number = 0
  for bs in plan.BeamSets:
    for b in bs.Beams:
      if b.Number > highest_number:
        highest_number = b.Number
  return highest_number + 1
