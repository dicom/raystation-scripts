# Import local files:
import beam_set_functions as BSF
import case_functions as CF
import region_codes as RC
import rois as ROIS
import structure_set_functions as SSF


def setup_beams(ss, examination, beam_set, isocenter, prescription, technique_name, energy_name, iso_index = 1, beam_index=1):
  '''Sets up beams or arcs, based on region code (i.e. treatment site).

    Args:
      ss (PyScriptObject): A RayStation StructureSet instance.
      examination (PyScriptObject): A RayStation Examination instance.
      beam_set (PyScriptObject]): A RayStation BeamSet instance.
      isocenter (PyScriptObject): A RayStation Point instance.
      prescription (Prescription): A Prescription instance.
      technique_name (str): The treatment technique (e.g. "3D-CRT" or "VMAT").
      energy_name (Prescription): Beam energy (e.g. "6" or "6 FFF").
      iso_index (int): Isocenter index. Defaults to 1.
      beam_index (int): Beam index. Defaults to 1.

    Returns:
      int: The number of beams created (typically 1 or 2).
    '''
  bolus = SSF.bolus(ss)
  if technique_name == '3D-CRT':
    # 3D-CRT:
    # Assume extremities (and an AP opposed beams setup):
    BSF.create_two_beams(beam_set, isocenter, energy = '6', name1 = 'Forfra', name2 = 'Bakfra', gantry_angle1 = '0', gantry_angle2 = '180', collimator_angle1 = '0', collimator_angle2 = '0', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    BSF.set_monitor_units(beam_set,['Forfra','Bakfra'], [130, 130] )
  else:
    # VMAT:
    # Brain:
    if prescription.region_code in RC.brain_whole_codes:
      # Whole brain:
      BSF.create_single_arc(beam_set, isocenter, iso_index=iso_index, beam_index=beam_index)
    elif prescription.region_code in RC.brain_partial_codes:
      # Partial brain:
      if prescription.is_stereotactic():
        # Stereotactic brain:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
      else:
        # Partial brain (ordinary fractionation):
        if SSF.partial_brain_conflict_oars(ss):
          BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '45', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
        else:
          BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    # Breast partial/whole/regional:
    elif prescription.region_code in RC.breast_partial_l_codes:
      BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '300', gantry_start_angle = '179', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.breast_partial_r_codes:
      BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '60', gantry_start_angle = '181', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.breast_l_codes:
      BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '285', gantry_start_angle = '179', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.breast_r_codes:
      BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '75', gantry_start_angle = '181', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.breast_bilateral_codes:
      beams = BSF.create_dual_arcs(beam_set, isocenter, energy = energy_name, gantry_stop_angles = ['75', '285'], gantry_start_angles = ['181', '179'], collimator_angles = ['5', '355'], iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    # Lung:
    elif prescription.region_code in RC.lung_and_mediastinum_codes:
      if prescription.region_code in RC.lung_r_codes:
        # Right:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '30', gantry_start_angle = '181', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
      elif prescription.region_code in RC.lung_l_codes:
        # Left:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '330', gantry_start_angle = '179', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
      else:
        # Mediastinum or both lungs:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.bladder_codes:
      # Bladder:
      BSF.create_single_arc(beam_set, isocenter, energy = energy_name, iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.prostate_codes:
      # Prostate:
      if SSF.has_roi_with_shape(ss, ROIS.ptv_56.name) or SSF.has_roi_with_shape(ss, ROIS.ptv__50.name):
        # With lymph nodes:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
      else:
        # Without lymph nodes:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.rectum_codes:
      # Rectum:
      BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
    elif prescription.region_code in RC.palliative_codes:
      # Palliative treatment:
      if prescription.fraction_dose > 8:
        # Stereotactic fractionation:
        BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
      else:
        # 'Normal' fractionation:
        if prescription.region_code in RC.whole_pelvis_codes:
          BSF.create_single_arc(beam_set, isocenter, energy = energy_name, collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
        else:
          if abs(isocenter.x) > 5:
            # Lateral treatment volume:
            if isocenter.x > 5 and CF.is_head_first_supine(examination) or not CF.is_head_first_supine(examination) and isocenter.x < -5:
              BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '330', gantry_start_angle = '179', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
            else:
              BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '30', gantry_start_angle = '181', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
          elif abs(isocenter.y) + 5 < abs(SSF.roi_center_y(ss, "External")):
            # Anterior treatment volume:
            BSF.create_single_arc(beam_set, isocenter, energy = energy_name, gantry_stop_angle = '250', gantry_start_angle = '110', collimator_angle = '5', iso_index=iso_index, beam_index=beam_index, bolus=bolus)
          else:
            BSF.create_single_arc(beam_set, isocenter, energy = energy_name, iso_index=iso_index, beam_index=beam_index, bolus=bolus)
  # Return the number of beams created:
  return len(list(beam_set.Beams))
