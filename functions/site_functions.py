'''This file contains a collection of functions for setting up treatment plan
settings (like objectives, clinical goals, treat and protect) for the various
treatment regions.
'''

# Import local files:
import clinical_goals
import objectives
import optimizers
import beam_functions as BF
import clinical_goal as CG
import patient_model_functions as PMF
import region_codes as RC
import rois as ROIS
import rt_site as SITE
import structure_set_functions as SSF


def bladder(ss, plan, prescription):
  '''Sets up a Site instance for bladder cases with the relevant parameters.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.Bladder(ss, plan, prescription)
  cg = clinical_goals.Bladder(ss, plan, prescription)
  site = SITE.Site(RC.bladder_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  site.optimizer = optimizers.Bladder(ss, plan, site, prescription)
  return site

def bone_stereotactic(ss, plan, prescription):
  '''Sets up a Site instance for bone SBRT cases with the relevant parameters.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.OtherSBRT(ss, plan, prescription)
  cg = clinical_goals.OtherSBRT(ss, plan, prescription)
  site = SITE.Site(RC.bone_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  site.optimizer = optimizers.General(ss, plan, site, prescription, adaptive_optimization=True)
  return site

def brain(pm, examination, ss, plan, prescription):
  '''Sets up a Site instance for brain cases with the relevant parameters.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.Brain(ss, plan, prescription, pm, examination)
  cg = clinical_goals.Brain(ss, plan, prescription)
  site = SITE.Site(RC.brain_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  # Set up treat ROI & margins for SRT:
  if prescription.is_stereotactic():
    BF.set_up_treat_or_protect_with_individual_margins(plan.BeamSets[0].Beams[0], prescription.target, 0.3, 0.3, 0.0, 0.0)
  site.optimizer = optimizers.Brain(ss, plan, site, prescription)
  return site

def breast(case, ss, plan, prescription, inferior_robustness_breast):
  '''Sets up a Site instance for breast cases with the relevant parameters.

  Args:
    case (PyScriptObject): A RayStation Case instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.
    inferior_robustness_breast (bool): A boolean informing whether or not to use
        inferior robustness on a breast target volume.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.Breast(ss, plan, prescription)
  cg = clinical_goals.Breast(ss, plan, prescription)
  site = SITE.Site(RC.breast_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  # Set up treat ROIs & margins for bilateral cases:
  if prescription.region_code in RC.breast_bilateral_codes:
    if SSF.has_roi(ss, ROIS.ptv_sbc_l.name):
      target_l = ROIS.ptv_sbc_l.name
    else:
      target_l = ROIS.ptv_c.name + '_L'
    if SSF.has_roi(ss, ROIS.ptv_sbc_r.name):
      target_r = ROIS.ptv_sbc_r.name
    else:
      target_r = ROIS.ptv_c.name + '_R'
    BF.set_up_treat_or_protect(plan.BeamSets[0].Beams[0], target_r, 1.5)
    BF.set_up_treat_or_protect(plan.BeamSets[0].Beams[1], target_l, 1.5)
  site.optimizer = optimizers.Breast(case, ss, plan, site, prescription, inferior_robustness_breast)
  return site

def lung(ss, plan, prescription):
  '''Sets up a Site instance for lung cases with the relevant parameters.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.Lung(ss, plan, prescription)
  cg = clinical_goals.Lung(ss, plan, prescription)
  site = SITE.Site(RC.lung_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  # Set up treat ROI & margins for SBRT:
  if prescription.is_stereotactic():
    BF.set_up_treat_or_protect_with_individual_margins(plan.BeamSets[0].Beams[0], prescription.target, 0.3, 0.3, 0.0, 0.0)
  site.optimizer = optimizers.General(ss, plan, site, prescription)
  return site

def palliative(ss, plan, prescriptions):
  '''Sets up a Site instance for palliative cases with the relevant parameters.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescriptions (list[Prescription]): A list of prescriptions for this case.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  prescription = prescriptions[0]
  obj = objectives.Other(ss, plan, prescription)
  cg = clinical_goals.Other(ss, plan, prescription)
  if len(prescriptions) > 1:
    for i in range(1, len(prescriptions)):
      # Add oar objectives for the additional beam set:
      obj.create_oar_objectives(ss, plan, prescriptions[i], i)
      es = plan.TreatmentCourse.EvaluationSetup
      cg.oars.extend(cg.create_oar_clinical_goals(ss, plan, prescriptions[i]))
  site = SITE.Site(RC.bone_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  site.optimizer = optimizers.General(ss, plan, site, prescription, adaptive_optimization=True)
  return site

def prostate(ss, plan, prescription):
  '''Sets up a Site instance for prostate cases with the relevant parameters.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.Prostate(ss, plan, prescription)
  cg = clinical_goals.Prostate(ss, plan, prescription)
  site = SITE.Site(RC.prostate_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  site.optimizer = optimizers.Prostate(ss, plan, site, prescription)
  return site

def rectum(ss, plan, prescription):
  '''Sets up a Site instance for rectum cases with the relevant parameters.

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescription (Prescription): The prescription for this treatment.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  obj = objectives.Rectum(ss, plan, prescription)
  cg = clinical_goals.Rectum(ss, plan, prescription)
  site = SITE.Site(RC.rectum_codes, obj.oars, obj.targets, cg.oars, cg.targets)
  site.optimizer = optimizers.Rectum(ss, plan, site, prescription)
  return site

def site(case, pm, examination, ss, plan, prescriptions, option=None):
  '''Forwards the parameters to the appropriate site function, based on
  region code.

  Args:
    case (PyScriptObject): A RayStation Case instance.
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    plan (PyScriptObject): A RayStation TreatmentPlan instance.
    prescriptions (list[Prescription]): A list of prescriptions
      (in most cases just a single Prescription).
    option (bool): A boolean informing whether or not to use
        inferior robustness on a breast target volume.

  Returns:
    Site: A Site instance with the relevant beam set parameters.
  '''
  ignore_identical = False
  prescription = prescriptions[0]
  if prescription.region_code in RC.brain_codes:
    # Brain:
    site = brain(pm, examination, ss, plan, prescription)
  elif prescription.region_code in RC.breast_codes:
    # Breast:
    site = breast(case, ss, plan, prescription, option)
  elif prescription.region_code in RC.lung_and_mediastinum_codes:
    # Lung:
    site = lung(ss, plan, prescription)
  elif prescription.region_code in RC.prostate_codes:
    # Prostate:
    site = prostate(ss, plan, prescription)
  elif prescription.region_code in RC.rectum_codes:
    # Rectum:
    site = rectum(ss, plan, prescription)
  elif prescription.region_code in RC.bladder_codes:
    # Bladder:
    site = bladder(ss, plan, prescription)
  elif prescription.region_code in RC.palliative_codes:
    # Palliative:
    if prescription.is_stereotactic():
      site = bone_stereotactic(ss, plan, prescription)
    else:
      site = palliative(ss, plan, prescriptions)
      if len(prescriptions) > 1:
        ignore_identical = True
  # Set up Clinical Goals:
  es = plan.TreatmentCourse.EvaluationSetup
  CG.setup_clinical_goals(ss, es, site, prescription, ignore_identical=ignore_identical)
  return site
