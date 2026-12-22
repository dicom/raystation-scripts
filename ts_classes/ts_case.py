# Import system libraries:
import sys
import math

# Import RayStation packages:
from connect import *

# Import local files:
import region_codes as RC
import rois as ROIS
import test_p as TEST


class TSCase(object):
  '''This class contains tests for the RayStation Case object.'''

  def __init__(self, case, ts_patient=None):
    '''Initializes the case test suite with the relevant RayStation instance.

    Args:
      case (PyScriptObject): The RayStation Case instance.
      ts_patient (TSPatient): The parent patient test suite instance.
    '''
    # RayStation object:
    self.case = case
    # Related test suite objects:
    self.ts_patient = ts_patient
    self.ts_plan = None
    self.ts_examinations = []
    self.ts_pois = []
    self.ts_rois = []
    self.ts_structure_sets = []
    if ts_patient:
      ts_patient.ts_case = self
      self.parent_param = ts_patient.param
    else:
      self.parent_param = None
    # Parameters:
    self.param = TEST.Parameter('Case', self.case.CaseName, self.parent_param)
    self.localization_point = TEST.Parameter('REF', '', self.param)
    self.examination = TEST.Parameter('Examination', '', self.param)
    # Attributes:
    self.has_target_volume = self.target_volume()

  def target_volume(self):
    '''Gives true/false if the case has has a target volume or not.

    Returns:
      bool: True if case has any target volumes, False if not.
    '''
    match = False
    for roi in self.case.PatientModel.RegionsOfInterest:
      if roi.Type in ('Gtv', 'Ctv', 'Ptv'):
       match = True
    return match

  def breath_measurement_point_for_lung_sbrt_test(self):
    '''Tests if a POI exists for specifying where the breath measurement point is.'''
    t = TEST.Test("For lunge stereotaksi (som behandles i DIBH) skal det finnes en 'Pust' POI for markering av målepunkt for pustebevegelse", True, self.param)
    # Only relevant to run this test for lung region and stereotactic treatment:
    if self.ts_plan.ts_beam_sets[0].ts_prescription.is_stereotactic() and self.ts_plan.ts_beam_sets[0].ts_label.label.region in RC.lung_codes:
      match = False
      for poi in self.case.PatientModel.PointsOfInterest:
        if poi.Name == 'Pust' or poi.Name == 'PUST':
          match = True
      if match:
        return t.succeed()
      else:
        return t.fail()

  def breath_measurement_point_not_in_gantry_shadow_for_lung_sbrt_test(self):
    '''Tests if the breath measurement point is not too far offset from the isocenter
    (such that it falls in the shadow of the gantry from the Catalyst camera's point of view).
    '''
    t = TEST.Test("For lunge stereotaksi (som behandles i DIBH) bør avstanden mellom isocenter og 'Pust' POIen ikke være såpass stor at pustepunktet kommer i skyggen av gantry (fra Catalyst kameraet sitt synspunkt)", True, self.param)
    # Only relevant to run this test for lung region and stereotactic treatment:
    if self.ts_plan.ts_beam_sets[0].ts_prescription.is_stereotactic() and self.ts_plan.ts_beam_sets[0].ts_label.label.region in RC.lung_codes:
      match = False
      for poi in self.case.PatientModel.PointsOfInterest:
        if poi.Name == 'Pust' or poi.Name == 'PUST':
          match = True
      if match:
        # The POI exists. Proceed to test the geometry between the POI and the isocenter:
        # Isocenter:
        iso = self.ts_plan.ts_beam_sets[0].ts_beams[0].beam.Isocenter.Position
        ss = self.ts_plan.ts_beam_sets[0].beam_set.GetStructureSet()
        for poi in ss.PoiGeometries:
          if poi.OfPoi.Name == 'Pust' or poi.OfPoi.Name == 'PUST':
            # Set (max/expected) breathing amplitude (cm):
            amplitude = 2
            # Catalyst camera angle:
            angle = 60
            # Maximum (realistic) catalyst height:
            max = 22
            # Catalyst realistic field of view along iso:
            iso_real_fov = max * math.tan(math.radians(angle))
            # Calculate difference in the height and long directions:
            delta_height = abs(iso.y - poi.Point.y)
            delta_long = poi.Point.z - iso.z
            # Catalyst realistic field of view at breath measurement point:
            breath_real_fov = (iso_real_fov - delta_long) / math.tan(math.radians(angle))
            delta_height_dibh = delta_height + amplitude
            if delta_height_dibh > breath_real_fov:
              t.expected = "<" + str(round(breath_real_fov, 1))
              return t.fail(round(delta_height_dibh, 1))
            else:
              return t.succeed()

  def dibh_control_examinations_present_on_dibh_case_test(self):
    '''For DIBH cases, tests that there are at least 2 DIBH control examinations present.'''
    t = TEST.Test("DIBH-planer skal ha minst to 'DIBH Kontroll' serier til stede i casen", ">=2", self.param)
    # Only relevant to run this test if the planning CT name includes 'DIBH':
    ce = get_current("Examination")
    if 'DIBH' in ce.Name.upper():
      # The DIBH test is only relevant for non-breast cases:
      if self.ts_plan.ts_beam_sets[0].ts_label.label.region not in RC.breast_codes:
        dibh_controls = 0
        for e in self.case.Examinations:
          if e.Name != ce.Name:
            # Assume it is a DIBH control series if it includes the string 'DIBH':
            if 'DIBH' in e.Name.upper():
              dibh_controls += 1
        if dibh_controls >= 2:
          return t.succeed()
        else:
          return t.fail(dibh_controls)

  def last_examination_used_test(self):
    '''Tests if the CT image series used for treatment planning is the most recent
    CT image series in this case.

    Note that while evaluating against other image series,
    non-CT modalities, CBCT series and CT image series having the same frame of
    reference UID as the primary image series are filtered out.
    '''
    t = TEST.Test("Den siste CT-serien som er tatt skal i utgangspunktet brukes til planlegging ", True, self.examination)
    # Pass this test for some known patients used for script development (typicall patients having multiple CT examinations):
    white_list_case_ids = [
      '84ca15f1-b5bd-44bd-9afa-6768a4ecf6de' # "Test, script"
    ]
    more_recent = None
    primary = get_current("Examination")
    primary_date = primary.GetExaminationDateTime()
    for examination in self.case.Examinations:
      current_date = examination.GetExaminationDateTime()
      if current_date and primary_date:
        if current_date > primary_date:
          description = examination.GetAcquisitionDataFromDicom()['SeriesModule']['SeriesDescription']
          frame_uid = examination.EquipmentInfo.FrameOfReference
          modality = examination.EquipmentInfo.Modality
          if modality == 'CT' and 'CBCT' not in description and frame_uid != primary.EquipmentInfo.FrameOfReference:
            more_recent = examination.Name
    if more_recent and not self.case.GetCaseUuid() in white_list_case_ids:
      return t.fail(more_recent)
    else:
      return t.succeed()

  def localization_points_for_gating_test(self):
    '''Tests if the same localization point is set in the free breathing CT and DIBH CT.'''
    t = TEST.Test("Skal være samme referansepunkt i både fripust CT og dyp innpust CT for planer som har gating-regionkode", True, self.localization_point)
    points = []
    if self.ts_plan.ts_beam_sets[0].ts_label.label.region and self.ts_plan.ts_beam_sets[0].ts_label.label.region in RC.breast_codes:
      for ts_structure_set in self.ts_structure_sets:
        if ts_structure_set.structure_set.LocalizationPoiGeometry.Point:
          points.append(ts_structure_set.structure_set.LocalizationPoiGeometry.Point)
      if len(points) >= 2:
        if points[0].x - points[1].x > 0.05 or points[0].y - points[1].y > 0.05 or points[0].z - points[1].z > 0.05:
          return t.fail()
        else:
          return t.succeed()

  def ctv_not_contracted_from_external_for_breast_case_with_virtual_bolus_test(self):
    '''Tests that the CTV is not contracted (e.q. 5 mm) beneath the external contour
    for breast cases with virtual bolus (in these cases, the CTV should go all the
    way out to the external contour).
    '''
    t = TEST.Test("CTV skal ha 0 mm contraction i forhold til External for bryst caser som har virtuell bolus (bolus definert i RayStation)", 0, self.param)
    # Is this a Breast case?
    if self.ts_plan.ts_beam_sets[0].ts_label.label.region in RC.breast_codes:
      # Do we have a virtual bolus present?
      match = False
      for roi in self.case.PatientModel.RegionsOfInterest:
        if roi.Name == 'Bolus' or roi.Type == 'Bolus':
          match = True
      if match:
        ctv = self.case.PatientModel.RegionsOfInterest['CTV']
        external_anterior_contraction = ctv.DerivedRoiExpression.Children[0].Children[1].AnteriorDistance
        if external_anterior_contraction > 0:
          return t.fail(external_anterior_contraction)
        else:
          return t.succeed()

  def virtual_bolus_without_density_override_test(self):
    '''Tests if there exists a virtual Bolus ROI in the case without a density override.'''
    t = TEST.Test("Når en case har virtuell bolus (bolus definert i RayStation), skal denne være definert med et Material (density override).", True, self.param)
    # Do we have a virtual bolus present?
    bolus = None
    for roi in self.case.PatientModel.RegionsOfInterest:
      if roi.Name == 'Bolus' or roi.Type == 'Bolus':
        bolus = roi
    if bolus:
      if bolus.RoiMaterial == None:
        return t.fail(None)
      else:
        return t.succeed()

  def z_water_roi_density_override_test(self):
    '''Tests that the zWater ROI (if present) does not contain a density override (material).'''
    t = TEST.Test("ROI 'zWater' skal ikke ha en tetthets-overstyring (material/density override).", False, self.param)
    z_water = None
    for roi in self.case.PatientModel.RegionsOfInterest:
      if roi.Name == 'zWater':
        z_water = roi
        break
    if z_water:
      if z_water.RoiMaterial != None:
        try:
          found = z_water.RoiMaterial.OfMaterial.Name
        except Exception:
          found = 'Material'
        return t.fail(found)
      else:
        return t.succeed()

  def case_has_prosthesis_roi_if_metal_is_present_in_examination_test(self):
    '''Tests that the case has a "Prosthesis" ROI if the examination contains metal
    (has a max HU of 3000 or more).

    FIXME: This test has been deactivated as it gave too many false positives.
    '''
    t = TEST.Test("Case skal inneholde en protese ROI med tetthet titan hvis ytterkonturen inneholder metall (indikert ved HU over 3000)", 'Prosthesis', self.examination)
    ce = get_current("Examination")
    # Determine max Hounsfield unit in examination:
    stats = ce.Series[0].ImageStack.GetIntensityStatistics(RoiName='External')
    max_hu_dict = stats['Max']
    max_hu = list(max_hu_dict.keys())[0]
    if max_hu >= 3000:
      # Determine if we have a prosthesis ROI:
      # (to avoid false positives, we have to also exclude cases with seeds)
      prosthesis_present = False
      for roi in self.case.PatientModel.RegionsOfInterest:
        if roi.Name in [ROIS.prosthesis.name, ROIS.prosthesis_r.name, ROIS.prosthesis_l.name, 'Marker1', 'Clips_L', 'Clips_R']:
          prosthesis_present = True
      if prosthesis_present:
        return t.succeed()
      else:
        return t.fail(None)
