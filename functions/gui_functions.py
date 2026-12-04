'''This file contains a collection of convenience functions for RayStation
GUI related tasks.
'''

# Import system libraries:
import clr, sys
from tkinter import *
from tkinter import messagebox

# Import RayStation packages:
from connect import *

# Import local files:
import beam_set_functions as BSF
import def_choices as DC
import fractionation_frame as FRAC_FRAME
import prescription_interpreter as PI
import patient_model_functions as PMF
import plan_choices as PC
import radio_button as RB
import radio_button_frame as FRAME
import region_code_frame as REGION_FRAME
import region_codes as RC
import rois as ROIS
import structure_set_functions as SSF


def check_region_codes(region_code, other_region_codes):
  '''Checks if the given region code is unique compared to a list of
  other region codes. If a duplicate exists, a dialogue windows with
  a warning is raised, and the script exits.

  Args:
    region_code (int, str): A region code.
    other_region_codes (list[str]): A list of region codes.
  '''
  codes = list(other_region_codes)
  codes.extend([str(region_code)])
  if len(list(set(codes))) != len(codes):
    title = "Ugyldig regionkode"
    text = "Ugyldig regionkode. Samme regionskode kan ikke brukes flere ganger!"
    messagebox.showinfo(title, text)
    sys.exit(0)

def collect_choices(options, root, choices):
  '''Collects the selected choices from the user in a radio button dialogue window.
  The choices may be recursive (specific selections leads to further sub-choices).

  Args:
    options (RadioButton): A Radiobutton setup with a selection of options.
    root (Tk): A Tkinter root window.
    choices (list[str]): An empty list (if run at the top level),
      or a list of string values (if run recursively).

  Returns:
    list[str]: A list of the choices made.
  '''
  # Set up GUI windows
  frame = FRAME.RadioButtonFrame(root, options)
  frame.grid(row = 0, column = 0)
  root.mainloop()
  # Extract information from the users's selections in the GUI:
  if frame.ok:
    (selection, value) = frame.get_results()
  elif not frame.ok:
    print ("Script execution cancelled by user...")
    sys.exit(0)
  else:
    messagebox.showinfo("Error.","Unexpected error.")
    sys.exit(0)
  choices.append(value)
  if selection.children:
    new_root = Toplevel()
    next_options = RB.RadioButton(selection.next_category.capitalize(), 'Velg ' + selection.next_category +':' , selection.children)
    selection = collect_choices(next_options, new_root, choices)
    choices.append(value)
  return choices

def collect_delete_choice(options, root, choices):
  '''Collects information from the users's input in the radiobutten dialogue window.

  Args:
    options (RadioButton): A Radiobutton setup with a selection of options.
    root (Tk): A Tkinter root window.
    choices (list[str]): An empty list (if run at the top level),
      or a list of string values (if run recursively).

  Returns:
    list[str]: A list of the choices made.
  '''
  # Set up GUI windows
  frame = FRAME.RadioButtonFrame(root,options)
  frame.grid(row = 0, column = 0)
  root.mainloop()
  # Extract information from the users's selections in the GUI:
  if frame.ok:
    (selection, value) = frame.get_results()
  elif not frame.ok:
    print ("Script execution cancelled by user...")
    sys.exit(0)
  else:
    messagebox.showinfo("Error.","Unexpected error.")
    sys.exit(0)
  choices.append(value)
  return choices

def collect_fractionation_choices(root, ss):
  '''Collects information from the dialogue window used in the plan script.
  This window has text fields for region_code, fraction_dose, nr_fractions
  and the user's initials. In addition to this, the total dose is also calculated.

  Args:
    root (Tk): A Tkinter root window.
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    int, float, float, str, float: Returns 5 parameters: region_code, fraction_dose, nr_fractions, initials, total_dose
  '''
  # Try to determine prescription settings:
  suggestion = PI.PrescriptionInterpreter(ss)
  # Set up GUI windows
  frame = FRAC_FRAME.FractionationFrame(root, rc=suggestion.region_code, fd=suggestion.fraction_dose, nr=suggestion.nr_fractions)
  frame.grid(row = 0, column = 0)
  root.mainloop()
  # Extract information from the users's selections in the GUI:
  if frame.ok:
    (region_code, fraction_dose, nr_fractions, initials) = frame.get_results()
    total_dose = nr_fractions * fraction_dose
  elif not frame.ok:
    print ("Script execution cancelled by user...")
    sys.exit(0)
  else:
    messagebox.showinfo("Error.","Unexpected error.")
    sys.exit(0)
  return (region_code, fraction_dose, nr_fractions, initials, total_dose)

def collect_target_strategy_and_region_codes(ss, nr_targets, prescription):
  '''Collects multiple region codes in cases where this needs to be collected.
  This is used for SBRT or palliative when there are multiple targets.
  In such cases, an extra form is displayed where the user can specify the
  region code(s) of the other target(s).

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    nr_targets (int): The number of targets.
    prescription (Prescription): A Prescription instance.

  Returns:
    str, list[str], list[int]: Returns 3 parameters: target_name, palliative_choices, region_codes
  '''
  region_codes = []
  target = None
  palliative_choices = None
  if nr_targets > 1:
    if prescription.region_code in RC.brain_codes + RC.lung_codes:
      if prescription.is_stereotactic():
        region_codes = multiple_beamset_form(ss, Toplevel())
        check_region_codes(prescription.region_code, region_codes)
        palliative_choices = ['sep_beamset_sep_iso']
      else:
        palliative_choices = palliative_beamset_form(ss, Toplevel())
        region_codes = multiple_beamset_form(ss, Toplevel())
        check_region_codes(prescription.region_code, region_codes)
    elif prescription.region_code in RC.palliative_codes:
      # For palliative cases with multiple targets:
      palliative_choices = palliative_beamset_form(ss, Toplevel())
      if palliative_choices[0] in ['sep_beamset_iso', 'sep_beamset_sep_iso']:
        region_codes = multiple_beamset_form(ss, Toplevel())
        check_region_codes(prescription.region_code, region_codes)
        if SSF.has_roi_with_shape(ss, ROIS.ctv1.name):
          target = ROIS.ctv1.name
        elif SSF.has_roi_with_shape(ss, ROIS.ctv2.name):
          target = ROIS.ctv2.name
        elif SSF.has_roi_with_shape(ss, ROIS.ctv3.name):
          target = ROIS.ctv3.name
        elif SSF.has_roi_with_shape(ss, ROIS.ctv4.name):
          target = ROIS.ctv4.name
      elif palliative_choices[0] == 'sep_plan':
        target = palliative_choices[1]
  return target, palliative_choices, region_codes

def determine_choices(prescription, root):
  '''Determines choice of treatment technique.
  For nearly all regions, a default value ("VMAT") is used.
  For extremeties, a selection of "3D-CRT" or "VMAT" is presented to the user in a dialogue window.

  Args:
    prescription (Prescription): A Prescription instance.
    root (Tk): A Tkinter root window.

  Returns:
    str, str: Returns 2 parameters: technique, technique_name
  '''
  # Default technique value, 'VMAT'
  technique = 'VMAT'
  # Default technique name, 'VMAT' or '3D-CRT'
  technique_name = 'VMAT'
  if prescription.region_code in RC.extremity_codes:
    # For extremities it may be practical to use 3D-CRT in some cases:
    # Determine which technique choices which will appear in the form
    techniques = RB.RadioButton('Planoppsett ', 'Velg planoppsett: ', PC.techniques)
    # Collects the selected choices from the user
    choices = collect_choices(techniques, root, [])
    # Chosen technique value, 'VMAT' or 'Conformal'
    technique = choices[0]
    # Chosen technique name, 'VMAT' or '3D-CRT'
    if technique == 'Conformal':
      technique_name = '3D-CRT'
    else:
      technique_name = 'VMAT'
  return technique, technique_name

def handle_breast_ptosis(root):
  '''Asks the user through a radio button dialogue window whether
  robustness planning for ptosis is wanted.

  Args:
    root (Tk): A Tkinter root window.

  Returns:
    bool: True if ptosis is selected. False if not.
  '''
  r_options = RB.RadioButton('Bryst: Planlegge med robusthet for ptose?', 'Velg:', PC.breast_robustness)
  robustness_choice = collect_choices(r_options, root, [])
  result = False
  for i in range(len(robustness_choice)):
    if robustness_choice[i] == 'ptosis':
      result = True
  return result

def handle_creation_of_new_roi_because_of_approved_structure_set(roi_name):
  '''Handles the situation of a crashed attempt to edit a roi that takes part
  in a structure set which has already been approved. In such situations
  a new ROI is created instead of changing the original ROI.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Opprettet roi: " + roi_name
  text = "Legg merke til at det har blitt opprettet en ny roi: " + roi_name + "\n\n" "Dette er fordi en tilsvarende roi finnes i et allerede godkjent struktursett." + "\n\n"  + "Hvis denne skal benyttes bør man oppdatere 'Clinical Goals' og evt 'Objectives'"
  messagebox.showinfo(title, text)

def handle_delete_roi_error(roi_name):
  '''Handles the situation when the attempt to delete a ROI results in a crash.
  A cause for this is typically that the structure set is approved.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Feilet å slette ROI"
  text = "Mislyktes å slette følgende ROI:" + "\n" + roi_name + "\n\n" + "Årsaken kan være at struktursettet er låst (signert)."
  messagebox.showinfo(title, text)

def handle_error_on_clinical_goal_creation(cg, normalized_tolerance, normalized_value, error):
  '''Handles the sitsuation of a missing ROI when trying to create a clinical goal.

  Args:
    cg (ClinicalGoal): A ClinicalGoal instance.
    normalized_tolerance (float): The normalized tolerance of the clinical goal.
    normalized_value (float): The normalized value of the clinical goal.
    error (Exception): The error captured when creation of the clinical goal occured.
  '''
  title = "Feilmelding!"
  text = "Det skjedde en feil ved opprettelse av følgende Clinical Goal:\n\n" + cg.text() + "\nNormalized tolerance: " + str(normalized_tolerance) + "\nNormalized value: " + str(normalized_value) + "\n\nFeilmelding:\n" + str(error.args[0]) + "\n\nTa kontakt med skript-ansvarlig for feilsøking!" # {An identical clinical goal already exists.}
  messagebox.showinfo(title, text)

def handle_existing_rois(pm, ss):
  '''Checks if any ROIs already exists, and if they have a contour in any structure set.
  If so, the user is asked if existing ROIs are to be deleted.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    ss (PyScriptObject): A RayStation StructureSet instance.

  Returns:
    Tk: Returns a Tk root window.
  '''
  if PMF.has_roi_with_contours(pm):
    delete = RB.RadioButton('Eksisterende ROIs oppdaget', 'Velg:', DC.delete)
    root = Tk()
    choice_d=[]
    delete_choice = collect_delete_choice(delete, root, choice_d)
    # Choices: yes, some, no
    for i in range(len(delete_choice)):
      if delete_choice[i] == 'yes':
        # All ROIs are to be deleted:
        PMF.delete_all_rois(pm)
      elif delete_choice[i] == 'some':
        # Only non-delineated ROIs are to be deleted:
        PMF.delete_rois_except_manually_contoured(pm, ss)
    root = Toplevel()
  else:
    root = Tk()
  return root

def handle_failed_model_based_segmentation(roi_name):
  '''Handles the situation of a crashed attempt to perform model based segmentation.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Feilet modell-basert segmentering"
  text = "Mislyktes i å gjøre modell-basert segmentering for følgende ROI:" + "\n" + roi_name + "\n\n" + "Årsaken er at CT-bildene ikke inneholder ROIen eller at programmet ikke fant den."
  messagebox.showinfo(title, text)

def handle_failed_translation_of_roi(roi_name):
  '''Handles the situation of a crashed attempt to move (translate) a ROI
  that takes part in a structure set which has already been approved.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Feilet flytting av: " + roi_name
  text = "Mislyktes i flytte " + roi_name + "\n\n" + "Årsaken er at en struktur med samme navn er godkjent i en tidligere plan." + "\n\n" + "Sjekk at plassering av " + roi_name + " er fornuftig!"
  messagebox.showinfo(title, text)

def handle_failed_creation_of_roi(roi_name):
  '''Handles the situation of a crashed attempt to create a ROI that takes
  part of a structure set which has already been approved.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Feilet opprettelse av: " + roi_name
  text = "Mislyktes i å opprette " + roi_name + "\n\n" + "Årsaken er at en struktur med samme navn er godkjent i en tidligere plan." + "\n\n"
  messagebox.showinfo(title, text)

def handle_invalid_prescription(prescription, region_text):
  '''Displays a warning for a prescription which is unknown for a given region code.
  The user is then given the choice to continue script execution or to stop.

  Args:
    prescription (Prescription): A Prescription instance.
    region_text (str): A region text.
  '''
  title = "Advarsel!"
  text = "Ukjent fraksjonering angitt!\n\nFraksjoneringen (" + prescription.description() + ") er ikke gjenkjent for følgende regionkode:\n" + str(prescription.region_code) + " (" + region_text + ")\n\nVennligst undersøk om du kan ha skrevet feil i fraksjonering eller regionkode, eller om dette eventuelt er en uvanlig fraksjonering som ikke står i prosedyren.\n\nØnsker du å fortsette?"
  result = messagebox.askquestion(title, text)
  # Stop script execution if the user clicks 'no' (on the question to continue):
  if result != 'yes':
    sys.exit(0)

def handle_missing_ptv():
  '''Handles the situation of a missing target (PTV).'''
  title = "Manglende ROI"
  text = "PTV er ikke definert."
  messagebox.showinfo(title, text)
  sys.exit(0)

def handle_missing_ctv_or_ptv():
  '''Handles the situation of a missing target (CTV or PTV).'''
  title = "Manglende ROI"
  text = "Verken CTV eller PTV er definert."
  message_box(title, text)
  sys.exit(0)

def handle_missing_external():
  '''Handles the situation of a missing external contour.'''
  title = "Manglende ROI"
  text = "Finner ingen 'External' eller 'Body'."
  messagebox.showinfo(title, text)
  sys.exit(0)

def handle_missing_roi_for_clinical_goal(roi_name):
  '''Handles the sitsuation of a missing ROI when trying to create a clinical goal.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Manglende ROI"
  text = "Mislyktes i å opprettte 'Clinical Goal' for følgende ROI:" + "\n" + roi_name + "\n\n" + "Årsaken er at ROIen mangler (eller at navnet er endret)"
  messagebox.showinfo(title, text)

def handle_missing_roi_for_derived_rois(target_name, source_names):
  '''Handles the situation of a missing ROI when trying to create a derived ROI.

  Args:
    target_name (str): The name of the ROI which couldn't be created.
    source_names (list[str]): A list of missing source ROIs.
  '''
  title = "Manglende ROI"
  text = "Mislyktes i å opprette følgende derived ROI:" + "\n" + target_name + "\n\n" + "Årsaken er at følgende source ROI mangler (eller har endret navn):" + "\n" + str(source_names)
  message_box(title, text)

def handle_missing_roi_for_objective(roi_name):
  '''Handles the situation of a missing (or empty) ROI when trying to create an optimization objective.

  Args:
    roi_name (str): A ROI name.
  '''
  title = "Manglende ROI"
  text = "Mislyktes i å opprettte 'Objective' for følgende ROI:" + "\n" + roi_name + "\n\n" + "Årsaken er at ROIen mangler, navnet er endret eller at den ikke har definert et volum."
  message_box(title, text)

def handle_missing_target(expected, present):
  '''Handles the situation of a missing target.

  Args:
    expected (list[str]): A list of expected ROI names.
    present (list[str]): A list of the ROI names which are present.
  '''
  title = "Manglende målvolum"
  text = "Mislyktes i å gjenkjenne målvolum for denne casen." + "\n\n" + "Årsaken er sannsynligvis at navngivingen på målvolumene avviker fra forventet nomenklatur.\n\n" + "Forventede målvolumskandidater:\n" + str(expected) + "\n\n" + "ROIer tilstede:\n" + str(present)
  messagebox.showinfo(title, text)
  sys.exit(0)

def handle_optimization_error(po, error):
  '''Handles an error occuring when doing beam set optimization.

  Args:
    po (PyScriptObject): A RayStation PlanOptimization instance.
    error (Exception): The error captured when performing beam set optimization.
  '''
  title = "Feilmelding!"
  msg = error.args[0]
  msg_intro = msg.partition('--- End of inner exception stack trace')[0]
  text = "Det skjedde en feil ved optimalisering av følgende beam set:\n" + po.OptimizedBeamSets[0].DicomPlanLabel + "\n\nFeilmelding:\n" + msg_intro + "\n\nEn vanlig årsak kan være manglende GPU til å gjøre beregninger på datamaskinen.\n\nHvis det ser ut til å være en annen feil, kan du vurdere å ta kontakt med skript-ansvarlig for feilsøking!"
  messagebox.showinfo(title, text)

def handle_primary_is_not_most_recent_ct():
  '''Handles the situation where the CT selected as primary is not the most recent CT in the case.'''
  title = "Primary image set"
  text = "CT-serien som er valgt som primary er ikke den siste CT-serien i denne casen." + "\n\n" + "Sjekk at inntegning ikke gjøres på feil CT-serie."
  message_box(title, text)

def message_box(title, text):
  '''Creates a Tk messagebox (dialogue window), displays text,
  and then destroys it when the user closes it.

  Args:
    title (str): The title of the dialogue window.
    text (str): The text to be displayed in the dialogue window.
  '''
  root = Tk()
  root.withdraw()
  messagebox.showinfo(title, text)
  root.destroy()

def multiple_beamset_form(ss, root):
  '''Extracts information from the users's input in the GUI.
  In this case we collect the region code of additional stereotactic or palliative targets

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    root (Tk): A Tkinter root window.

  Returns:
    list[int]: A list of region codes.
  '''
  # Set up GUI windows
  frame = REGION_FRAME.RegionCodeFrame(root, ss)
  frame.grid(row = 0, column = 0)
  root.mainloop()
  # Extract information from the users's selections in the GUI
  if frame.ok:
    region_codes = frame.get_results()
  elif not frame.ok:
    print ("Script execution cancelled by user...")
    sys.exit(0)
  else:
    messagebox.showinfo("Error.","Unexpected error.")
    sys.exit(0)
  return region_codes

def palliative_beamset_form(ss, root):
  '''Extracts information from the users's input in the GUI.
  In this case we collect the set up of plans/beam sets.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    root (Tk): A Tkinter root window.

  Returns:
    list[str]: A list of the choices made.
  '''
  beam_set_options = RB.RadioButton('Multiple målvolum oppdaget', 'Velg ønsket oppsett for plan/beam set: ', PC.beam_set_choices(ss))
  choices = collect_choices(beam_set_options, root, [])
  return choices
