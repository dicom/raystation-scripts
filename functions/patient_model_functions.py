'''This file contains a collection of convenience functions for RayStation PatientModel instances.'''

# Import system libraries:
from __future__ import division

# Import local files:
import colors as COLORS
import gui_functions as GUIF
import margin as MARGIN
import roi as ROI
import rois as ROIS
import structure_set_functions as SSF


def bolus(pm):
  '''Indicates whether a Bolus exists in this patient model.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.

  Returns:
    bool: True if a ROI with type 'Bolus' exists in patient model (and False if not).
  '''
  match = False
  for roi in pm.RegionsOfInterest:
    if roi.Type == 'Bolus':
      match = True
  return match

def bolus_names(pm):
  '''Gives a list of Bolus ROI names.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.

  Returns:
    list[str]: A list with the names of all ROIs of type 'Bolus' which exists
      in this patient model (or an empty list if none are present).
  '''
  match = []
  for roi in pm.RegionsOfInterest:
    if roi.Type == 'Bolus':
      match.append(roi.Name)
  return match

def create_algebra_roi(pm, examination, ss, roi):
  '''Creates an algebra roi from a ROIAlgebra instance.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi (ROIAlgebra): A ROIAlgebra instance.
  '''
  if not SSF.has_roi(ss, roi.name):
    rs_roi = pm.CreateRoi(Name = roi.name, Color = roi.color, Type = roi.type)
  else:
    rs_roi = pm.RegionsOfInterest[roi.name]
  # Get ROI geometry:
  roi_geometry = SSF.rg(ss, roi.name)
  # Make sure that all ROI sources exists:
  missing = []
  sources = list(roi.sourcesA) # (we need to make sure that we're working on a copy of this list)
  sources.extend(roi.sourcesB)
  for source_roi in sources:
    if not SSF.has_roi(ss, source_roi.name):
      missing.append(source_roi.name)
  if len(missing) == 0:
    # Trying to create an algebra on an approved ROI may crash RayStation, so we should check for this:
    if not SSF.is_approved_roi_structure(ss, roi.name):
      roi_geometry.OfRoi.CreateAlgebraGeometry(
        Examination = examination,
        ExpressionA = roi.expressionA(),
        ExpressionB = roi.expressionB(),
        ResultOperation =roi.operator,
        ResultMarginSettings = roi.result_margin_settings()
      )
      roi_geometry.OfRoi.SetAlgebraExpression(
        ExpressionA = roi.expressionA(),
        ExpressionB = roi.expressionB(),
        ResultOperation =roi.operator,
        ResultMarginSettings = roi.result_margin_settings()
      )
      roi_geometry.OfRoi.UpdateDerivedGeometry(Examination = examination)
    else:
      GUIF.handle_failed_creation_of_roi(roi.name)
  else:
    GUIF.handle_missing_roi_for_derived_rois(roi.name, missing)
  return rs_roi

def create_couch(patient_db, pm, ss, examination):
  '''Creates a couch (support) ROI from a couch template.

  Args:
    patient_db (PyScriptObject): A RayStation PatientDB instance.
    pm (PyScriptObject): A RayStation PatientModel instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    examination (PyScriptObject): A RayStation Examination instance.
  '''
  exists = False
  for pm_roi in pm.RegionsOfInterest:
    if pm_roi.Name == 'Couch':
      #pm_roi.DeleteRoi()
      exists = True
      break
  # For existing Couch, ideally we would copy the ROI geometry from the existing Couch to this new examination.
  # However it doesnt seem to be possible to copy ROI geometries in RayStation (unless examinations
  # are co-registered, which may not always be the case). For now we'll just let the Couch remain undefined.
  if not exists:
    # Create ROI and ROI geometry:
    templateInfo = patient_db.GetPatientModelTemplateInfo()
    for i in range(0, len(templateInfo)):
      template = patient_db.LoadTemplatePatientModel(templateName = templateInfo[i]['Name'], lockMode = 'Read')
      if template.Name == 'Bordtopp tykk':
        pm.CreateStructuresFromTemplate(
          SourceTemplate=template,
          SourceExaminationName= 'CT 1',
          SourceRoiNames=[ROIS.couch.name],
          SourcePoiNames=[],
          AssociateStructuresByName=False,
          TargetExamination=examination,
          InitializationOption='AlignImageCenters'
        )
        # Get the box coordinates of the couch:
        ss = pm.StructureSets[examination.Name]
        couch_geometry = ss.RoiGeometries['Couch']
        couch_box = couch_geometry.GetBoundingBox()
        # Box coordinates of examination:
        examination_box = examination.Series[0].ImageStack.GetBoundingBox()
        # Slice thickness:
        slice_thickness = abs(examination.Series[0].ImageStack.SlicePositions[1] - examination.Series[0].ImageStack.SlicePositions[0])
        # Aim to apply a margin which extends the couch geometry to within one slice from the ends of the CT scan:
        # Inferior/caudal margin (must be minimum 0, maximum 15):
        margin_inferior = couch_box[0].z - (examination_box[0].z + slice_thickness)
        margin_inferior = max(margin_inferior, 0)
        margin_inferior = min(margin_inferior, 15)
        # Superior/cranial margin (must be minimum 0, maximum 15):
        margin_superior = examination_box[1].z - (couch_box[1].z + slice_thickness)
        margin_superior = max(margin_superior, 0)
        margin_superior = min(margin_superior, 15)
        # Create corresponding margin object:
        couch_margin = MARGIN.Expansion(margin_superior, margin_inferior, 0.0, 0.0, 0.0, 0.0)
        # Create extended couch ROI recipe object:
        couch_extended = ROI.ROIExpanded('Couch_extended', 'Support', COLORS.couch, ROIS.couch, margins = couch_margin)
        # Create extended couch ROI in RayStation:
        create_expanded_roi(pm, examination, ss, couch_extended)
        # Set the material of the extended couch ROI ('Bordtopp (tykk)'):
        pm.RegionsOfInterest['Couch_extended'].SetRoiMaterial(Material=pm.Materials[0])
        # Delete the original Couch ROI:
        pm.RegionsOfInterest['Couch'].DeleteRoi()
        # Rename the extended Couch:
        pm.RegionsOfInterest['Couch_extended'].Name = 'Couch'

def create_dls_roi(pm, examination, roi_dls):
  '''Creates deep learning segmentation ROI from a ROIDLS instance.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    roi_dls (ROIDLS): A ROIDLS instance.
  '''
  assert roi_dls.__class__.__name__ == 'ROIDLS', "roi_dls is not a ROIDLS: %r" % roi_dls
  examination.RunDeepLearningSegmentationWithCustomRoiNames(ModelAndRoiNames={
    roi_dls.model: {
      roi_dls.name: roi_dls.lib_name
    }
  })

def create_dls_rois(pm, examination, dls_rois):
  '''Creates deep learning segmentation ROIs from a list of ROIDLS objects.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    dls_rois (list[ROIDLS]): A list of DLS ROI instances.
  '''
  dls_dict = {}
  for roi in dls_rois:
    if roi.model in dls_dict:
      # Model exists, add key-value pair:
      dls_dict[roi.model][roi.name] = roi.lib_name
    else:
      # No ROIs added with this model yet, so we will create a dict for this model:
      dls_dict[roi.model] = {roi.name: roi.lib_name}
  examination.RunDeepLearningSegmentationWithCustomRoiNames(ModelAndRoiNames=dls_dict)

def create_empty_roi(pm, roi):
  '''Creates an empty ROI from a ROI object.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    roi (ROI): The ROI instance to be used for setting up the ROI.
  '''
  pm.CreateRoi(Name = roi.name, Color = roi.color, Type = roi.type)

def create_expanded_roi(pm, examination, ss, roi):
  '''Creates a derived ROI geometry with a uniform margin expanded from a specified source ROI.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi (ROIExpanded): The instance to be used for setting up the expanded ROI.
  '''
  pm.CreateRoi(Name = roi.name, Color = roi.color, Type = roi.type)
  # Get ROI geometry:
  roi_geometry = SSF.rg(ss, roi.name)
  # Make sure that the source ROI exists:
  if SSF.has_roi(ss, roi.source.name):
    roi_geometry.OfRoi.CreateMarginGeometry(
      Examination = examination,
      SourceRoiName = roi.source.name,
      MarginSettings = roi.margin_settings
    )
    roi_geometry.OfRoi.SetMarginExpression(
      SourceRoiName = roi.source.name,
      MarginSettings = roi.margin_settings
    )
    roi_geometry.OfRoi.UpdateDerivedGeometry(Examination = examination)
  else:
    GUIF.handle_missing_roi_for_derived_rois(roi.name, [roi.source.name])

def create_external_geometry(pm, examination, ss):
  '''Creates an external ROI geometry.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
  '''
  exists = False
  for roi in pm.RegionsOfInterest:
    if roi.Name == ROIS.external.name:
      exists = True
      break
  if not exists:
    pm.CreateRoi(Name = ROIS.external.name, Color = ROIS.external.color, Type = ROIS.external.type)
  # Create the external ROI geometry (if it is editable):
  if ss.RoiGeometries[ROIS.external.name].IsRoiGeometryEditable():
    pm.RegionsOfInterest[ROIS.external.name].CreateExternalGeometry(Examination=examination, ThresholdLevel=None)

def create_localization_point(pm, examination):
  '''Creates a localization point (if one doesn't already exist).

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
  '''
  match = False
  for poi in pm.PointsOfInterest:
    if poi.Type == 'LocalizationPoint':
      match = True
  if not match:
    pm.CreatePoi(Examination = examination, Name = 'Ref', Color = COLORS.ref , Type = 'LocalizationPoint')

def create_model_roi(pm, examination, roi):
  '''Creates model based ROIs.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    roi (ROI): The ROI instance to be used for MBS initialization.
  '''
  # Model based segmentation sometimes crashes. We need to catch these situations to allow scripts to go on:
  try:
    pm.MBSAutoInitializer(
      MbsRois=[{'CaseType': roi.case, 'ModelName': roi.model, 'RoiName': roi.name, 'RoiColor': roi.color}],
      CreateNewRois=True, Examination=examination, UseAtlasBasedInitialization=True
    )
    pm.AdaptMbsMeshes(Examination=examination, RoiNames=[roi.name])
  except:
    try:
      pm.MBSAutoInitializer(
        MbsRois=[{'CaseType': roi.case, 'ModelName': roi.model, 'RoiName': roi.name, 'RoiColor': roi.color}],
        CreateNewRois=True, Examination=examination, UseAtlasBasedInitialization=False
      )
    except SystemError:
      # Display a message to the user:
      GUIF.handle_failed_model_based_segmentation(roi.name)

def create_poi(pm, examination, name, type, color):
  '''Creates a POI (if one doesn't already exist with the same name).

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    name (str): Name of the POI.
    type (str): The POI type.
    color (str): Color of the POI.
  '''
  match = False
  for poi in pm.PointsOfInterest:
    if poi.Name == name:
      match = True
  if not match:
    pm.CreatePoi(Examination = examination, Name = name, Color = color , Type = type)

def create_cornea_and_retina_rois(pm, examination, ss):
  '''Creates Cornea and Retina ROIs (based on geometric processing of the
  eye and lens ROIs).

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
  '''
  for roi in [ROIS.eye_l, ROIS.eye_r]:
    # Configure for left or right side:
    if roi == ROIS.eye_l:
      box_roi = ROIS.box_l
      box_roi_name = pm.GetRoiNameWithRespectToExistingRois(DesiredRoiName=ROIS.box_l.name, ExaminationName=examination.Name)
      wall_roi = ROIS.z_eye_l
      ROIS.z_eye_l.name = pm.GetRoiNameWithRespectToExistingRois(DesiredRoiName=ROIS.z_eye_l.name, ExaminationName=examination.Name)
      lens_roi = ROIS.lens_l
      retina_roi = ROIS.retina_l
      cornea_roi = ROIS.cornea_l
      eye_roi = ROIS.eye_l
    elif roi == ROIS.eye_r:
      box_roi = ROIS.box_r
      box_roi_name = pm.GetRoiNameWithRespectToExistingRois(DesiredRoiName=ROIS.box_r.name, ExaminationName=examination.Name)
      wall_roi = ROIS.z_eye_r
      ROIS.z_eye_r.name = pm.GetRoiNameWithRespectToExistingRois(DesiredRoiName=ROIS.z_eye_r.name, ExaminationName=examination.Name)
      lens_roi = ROIS.lens_r
      retina_roi = ROIS.retina_r
      cornea_roi = ROIS.cornea_r
      eye_roi = ROIS.eye_r
    # Make sure lens and eye ROIs exists before we attempty creating dependent ROIs:
    if SSF.has_named_roi_with_contours(ss, lens_roi.name) and SSF.has_named_roi_with_contours(ss, eye_roi.name):
      # Create a box, using the lens geometry:
      center_x = SSF.roi_center_x(ss, lens_roi.name)
      center_z = SSF.roi_center_z(ss, lens_roi.name)
      lens_roi_box = ss.RoiGeometries[lens_roi.name].GetBoundingBox()
      y_min = lens_roi_box[1].y
      if y_min > 0:
        y_min = -lens_roi_box[1].y
      box = pm.CreateRoi(Name = box_roi_name, Color = box_roi.color, Type = box_roi.type)
      pm.RegionsOfInterest[box_roi.name].CreateBoxGeometry(Size={ 'x': 5, 'y': 5, 'z': 4}, Examination = examination, Center = { 'x': center_x, 'y': y_min+2.5, 'z': center_z })
      # Create an eye wall:
      create_wall_roi(pm, examination, ss, wall_roi)
      # Create retina and cornea:
      if not SSF.is_approved_roi_structure(ss, roi.name):
        # If these ROIs already exists, delete them:
        delete_roi(pm, retina_roi.name)
        delete_roi(pm, cornea_roi.name)
        # Create ROIs:
        cornea = ROI.ROIAlgebra(cornea_roi.name, cornea_roi.type, cornea_roi.color, sourcesA = [wall_roi], sourcesB = [box_roi], operator = 'Subtraction')
        retina = ROI.ROIAlgebra(retina_roi.name, retina_roi.type, retina_roi.color, sourcesA = [wall_roi], sourcesB = [box_roi], operator = 'Intersection')
        create_algebra_roi(pm, examination, ss, cornea)
        create_algebra_roi(pm, examination, ss, retina)
      # Clean up temporary ROIs:
      delete_roi(pm, box_roi_name)
      delete_roi(pm, wall_roi.name)
    else:
      GUIF.handle_missing_roi_for_derived_rois(retina_roi.name, lens_roi.name)

def create_stereotactic_body_geometry(pm, examination, ss):
  '''Creates a body ROI geometry for brain stereotactic cases.

  As there can only be one External ROI, another external like ROI is created
  for brain stereotactic treatments, called 'Body', where only the patient
  anatomy is included in the geometry (fixation equipment is excluded).
  This Body ROI is the same as the normal 'External' for other patient groups.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
  '''
  body = None
  try:
    body = pm.RegionsOfInterest[ROIS.body.name]
    ss.RoiGeometries[ROIS.body.name].DeleteRoiGeometry()
  except:
    if pm.GetRoiNameWithRespectToExistingRois(DesiredRoiName=ROIS.body.name, ExaminationName=examination.Name) == ROIS.body.name:
      body = pm.CreateRoi(Name = ROIS.body.name, Color = ROIS.body.color, Type = ROIS.body.type)
  if ss.RoiGeometries[ROIS.body.name].IsRoiGeometryEditable():
    body.CreateExternalGeometry(Examination = examination, ThresholdLevel = None)

def create_stereotactic_external_geometry(pm, examination, ss):
  '''Creates an external ROI geometry used for brain stereotactic treatments,
  where fixation and mask is included in the external geometry.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
  '''
  external = None
  try:
    external = pm.RegionsOfInterest[ROIS.external.name]
    ss.RoiGeometries[ROIS.external.name].DeleteRoiGeometry()
  except:
    if pm.GetRoiNameWithRespectToExistingRois(DesiredRoiName=ROIS.external.name, ExaminationName=examination.Name) == ROIS.external.name:
      external = pm.CreateRoi(Name = ROIS.external.name, Color = ROIS.external.color, Type = ROIS.external.type)
  if ss.RoiGeometries[ROIS.external.name].IsRoiGeometryEditable():
    external.CreateExternalGeometry(Examination = examination, ThresholdLevel = -980)

def create_wall_roi(pm, examination, ss, roi_wall):
  '''Creates a wall ROI as a derived ROI on the given examination.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_wall (ROIWall): A ROIWall instance.
  '''
  pm.CreateRoi(Name=roi_wall.name, Color=roi_wall.color, Type=roi_wall.type)
  roi_geometry = SSF.rg(ss, roi_wall.name)
  # Make sure that the source ROI exists:
  if SSF.has_roi(ss, roi_wall.source.name):
    roi_geometry.OfRoi.SetWallExpression(SourceRoiName=roi_wall.source.name, OutwardDistance=roi_wall.outward_dist, InwardDistance=roi_wall.inward_dist)
    roi_geometry.OfRoi.UpdateDerivedGeometry(Examination=examination, Algorithm="Auto")
  else:
    GUIF.handle_missing_roi_for_derived_rois(roi_wall.name, [roi_wall.source.name])

def delete_all_rois(pm):
  '''Deletes all ROIs from the patient model.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
  '''
  rois = pm.RegionsOfInterest
  for i in reversed(range(len(rois))):
    rois[i].DeleteRoi()

def delete_derived_or_empty_contoured_roi(pm, roi):
  '''Deletes the ROI from the RayStation patient model,
  as long as it is either empty (in all structure sets) or derived.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    roi (ROI): A ROI instance.
  '''
  # Iterate ROIs and find matching ROI:
  for pm_roi in pm.RegionsOfInterest:
    if pm_roi.Name == roi.name:
      if pm_roi.DerivedRoiExpression:
        # When it is derived, we delete it:
        try:
          pm_roi.DeleteRoi()
        except:
          pass
      else:
        # When it is non-derived, we will only delete it if it is empty:
        # Assume a ROI can be deleted, until we find otherwise:
        delete = True
        for ss in pm.StructureSets:
          if not is_empty(ss, roi):
            delete = False
            break
        if delete:
          try:
            pm_roi.DeleteRoi()
          except:
            pass
      break

def delete_matching_rois(pm, rois):
  '''Deletes any ROIs in the patient model which matches the given list of ROIs.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    rois (list[ROI]): A list of ROIs.
  '''
  delete_list = []
  for pm_roi in pm.RegionsOfInterest:
    for roi in rois:
      if pm_roi.Name == roi.name:
        delete_list.append(pm_roi.Name)
  for roi_name in delete_list:
    pm.RegionsOfInterest[roi_name].DeleteRoi()

def delete_roi(pm, roi_name):
  '''Deletes the given ROI from the patient model.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    roi_name (str): A ROI name.
  '''
  for roi in pm.RegionsOfInterest:
    if roi.Name == roi_name:
      roi.DeleteRoi()

def delete_rois_except_manually_contoured(pm, ss):
  '''Deletes existing ROIs, except those which are manually contoured in the
  given structure set.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
  '''
  delete_list = []
  for pm_roi in pm.RegionsOfInterest:
    if pm_roi.DerivedRoiExpression:
      # Delete all derived ROIs:
      delete_list.append(pm_roi.Name)
    else:
      # For manual ROIs, only empty ones are deleted:
      if is_empty_by_name(ss, pm_roi.Name):
        delete_list.append(pm_roi.Name)
  for roi_name in delete_list:
    pm.RegionsOfInterest[roi_name].DeleteRoi()

def exclude_roi_from_export(pm, roi_name):
  '''Excludes the given ROI from from export.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    roi_name (str): A ROI name.
  '''
  try:
    roi = pm.RegionsOfInterest[roi_name]
  except:
    print(roi_name + " could not be excluded from export because this ROI does not exist in the patient model")
  else:
    if not roi.ExcludeFromExport:
      # Note that ROIs with set material cannot be excluded from export.
      if not roi.RoiMaterial:
        pm.ToggleExcludeFromExport(ExcludeFromExport = True, RegionOfInterests=[roi_name], PointsOfInterests=[])

def exclude_rois_from_export(pm):
  '''Excludes "Other" & "Undefined" ROIs from export
  (as well as some other selected ROIs).

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
  '''
  whitelist = ['Clips_L', 'Clips_R',
    'Mask_PTV', 'Mask_PTV1', 'Mask_PTV2', 'Mask_PTV3', 'Mask_PTV4',
    'SurgicalBed_L', 'SurgicalBed_R', 'zSOM_Robustness_L', 'zSOM_Robustness_R'
  ]
  organ_exclude = ['BowelBag_Draft', 'Brain-Brainstem', 'Brain-GTV', 'Brain-PTV', 'Lungs-IGTV']
  exclude_list = []
  for pm_roi in pm.RegionsOfInterest:
    if pm_roi.Type in ['Control', 'Other', 'Undefined']:
      # ROIs of these types will be excluded from export unless they are whitelisted:
      if not pm_roi.ExcludeFromExport:
        if not pm_roi.Name in whitelist:
          exclude_list.append(pm_roi.Name)
    elif pm_roi.Name in organ_exclude:
      # ROIs of these types will be included from export unless they are marked for exclusion:
      exclude_list.append(pm_roi.Name)
  if len(exclude_list) > 0:
    pm.ToggleExcludeFromExport(ExcludeFromExport = True, RegionOfInterests=exclude_list, PointsOfInterests=[])

def get_structure_set(pm, examination):
  '''Gives the structure set that corresponds to the given examination in
  this patient model.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.

  Returns:
    PyScriptObject: The StructureSet instance associated with the given Examination.
  '''
  ss = pm.StructureSets[examination.Name]
  if ss:
    return ss

def has_any_approved_structure_set(pm):
  '''Checks if the patient model has any approved structure set.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.

  Returns:
    bool: True if any structure set (or sub structure set) is approved,
      (and False if not).
  '''
  match = False
  for ss in pm.StructureSets:
    for sub_ss in ss.SubStructureSets:
      if sub_ss.Review:
        if sub_ss.Review.ApprovalStatus == 'Approved':
          match = True
  return match

def has_defined_ctv_or_ptv(pm, examination):
  '''Checks if the structure set associated with the given examination
  contains any CTV or PTV with contours.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    examination (PyScriptObject): A RayStation Examination instance.

  Returns:
    bool: True if a CTV or PTV with contours exists in the examination's structure set
      (and False if not).
  '''
  match = False
  structure_set = get_structure_set(pm, examination)
  for rg in structure_set.RoiGeometries:
    if rg.OfRoi.Type == 'Ctv' and rg.HasContours():
      match = True
    elif rg.OfRoi.Type == 'Ptv' and rg.HasContours():
      match = True
  return match

def has_roi(pm, roi_name):
  '''Checks if the given ROI name exists in this patient model.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    roi_name (str): A ROI name.

  Returns:
    bool: True if a ROI with the given name exits in this patient model
      (and False if not).
  '''
  match = False
  for roi in pm.RegionsOfInterest:
    if roi.Name == roi_name:
      match = True
  return match

def has_roi_with_contours(pm):
  '''Checks if the patient model has any ROIs with a contour
  (meaning any of its structure sets has any ROI geometry with a contour).

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.

  Returns:
    bool: True if a ROI with a contour exits in this patient model
      (and False if not).
  '''
  match = False
  for ss in pm.StructureSets:
    if SSF.has_roi_with_contours(ss):
      match = True
      break
  return match

def is_empty(ss, roi):
  '''Checks if the given ROI is empty (does not have a ROIGeometry with a
  contour in this structure set).

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi (ROI): A ROI instance.

  Returns:
    bool: True if the ROIGeometry has no contours, and False if it has contours.
  '''
  for rg in ss.RoiGeometries:
    if rg.OfRoi.Name == roi.name:
      if not rg.HasContours():
        return True
      else:
        return False

def is_empty_by_name(ss, roi_name):
  '''Checks if the given ROI is empty (does not have a ROIGeometry with a
  contour in this structure set).

  Args:
    ss (PyScriptObject): A RayStation StructureSet instance.
    roi_name (str): A ROI name.

  Returns:
    bool: True if the ROIGeometry has no contours, and False if it has contours.
  '''
  for rg in ss.RoiGeometries:
    if rg.OfRoi.Name == roi_name:
      if not rg.HasContours():
        return True
      else:
        return False

def set_all_undefined_rois_to_organ_type_other(pm):
  '''Changes OrganType to "Other" for all ROIs in the given patient model which are of type "Undefined" or "Marker".

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
  '''
  for roi in pm.RegionsOfInterest:
    if roi.Type in ['Undefined', 'Marker']:
      try:
        roi.OrganData.OrganType = 'Other'
      except Exception as e:
        if e.__class__.__name__ == 'InvalidOperationException':
          # If ROI is approved and cannot be mutated, ignore the exception and proceed:
          pass
        else:
          raise e

def translate_couch(pm, ss, examination, external_name, couch_thickness = 5.55):
  '''Translates the couch to be positioned close to the patient in the
  anterior-posterior direction and centers it in the left-right direction.

  Args:
    pm (PyScriptObject): A RayStation PatientModel instance.
    ss (PyScriptObject): A RayStation StructureSet instance.
    examination (PyScriptObject): A RayStation Examination instance.
    external_name (str): The name of the external ROI.
    couch_thickness (float): The thickness of the couch in the AP direction (in cm).
      Defaults to 5.55.
  '''
  # Only attempt manipulation if there is actually a ROI geometry:
  if ss.RoiGeometries[ROIS.couch.name].PrimaryShape:
    # Proceed only if the ROI geometry is actually editable:
    if ss.RoiGeometries[ROIS.couch.name].IsRoiGeometryEditable():
      ext_box = ss.RoiGeometries[external_name].GetBoundingBox()
      ext_center = SSF.roi_center_x(ss, external_name)
      if abs(ext_center) > 5:
        ext_center = 0
      couch_center_x = SSF.roi_center_x(ss, ROIS.couch.name)
      couch_box = ss.RoiGeometries[ROIS.couch.name].GetBoundingBox()
      y_translation = -(abs(couch_box[1].y - ext_box[1].y) - couch_thickness)
      x_translation = ext_center - couch_center_x
      transMat = {
        'M11':1.0,'M12':0.0,'M13':0.0,'M14':x_translation,
        'M21':0.0,'M22':1.0,'M23':0.0,'M24':y_translation,
        'M31':0.0,'M32':0.0,'M33':1.0,'M34':0.0,
        'M41':0.0,'M42':0.0,'M43':0.0,'M44':1.0
      }
      pm.RegionsOfInterest[ROIS.couch.name].TransformROI3D(Examination=examination, TransformationMatrix=transMat)
