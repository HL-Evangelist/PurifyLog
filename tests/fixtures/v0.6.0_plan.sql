BEGIN TRANSACTION;
CREATE TABLE antibiotics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT
);
INSERT INTO "antibiotics" VALUES(1,'Kanamycin',NULL);
INSERT INTO "antibiotics" VALUES(2,'Ampicillin',NULL);
INSERT INTO "antibiotics" VALUES(3,'Streptomycin',NULL);
INSERT INTO "antibiotics" VALUES(4,'Chloramphenicol',NULL);
CREATE TABLE app_settings (
    key TEXT PRIMARY KEY,
    value TEXT
);
INSERT INTO "app_settings" VALUES('database_uid','a92abeec-d93e-43af-847c-480f6185f7b4');
INSERT INTO "app_settings" VALUES('anonymisation_salt','052149c7-1fd7-4539-9b0e-70f366e6729a');
CREATE TABLE audit_events (
          id INTEGER PRIMARY KEY, event_at TEXT NOT NULL, table_name TEXT NOT NULL,
          record_id INTEGER NOT NULL, action TEXT NOT NULL,
          old_json TEXT, new_json TEXT, actor_person_id INTEGER);
INSERT INTO "audit_events" VALUES(1,'2026-10-18T17:13:28.843Z','people',1,'insert',NULL,'{"id":1,"uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","display_name":"Josiah Carberry (ORCID test record)","orcid":"0000-0002-1825-0097","google_scholar_id":null,"email":null,"affiliation":"Brown University","ror_id":"05gq02987","role":"Demo user","orcid_status":"format_checked","orcid_public_name":null,"orcid_checked_at":null,"share_in_exports":1,"active":1,"notes":"Fictitious researcher that ORCID uses for testing. Replace with your lab members (People page).","created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z"}',NULL);
INSERT INTO "audit_events" VALUES(2,'2026-10-18T17:13:28.853Z','constructs',1,'insert',NULL,'{"id":1,"internal_id":"DEMO001","target_name":"Demo kinase domain","description":"Synthetic demo record (invented sequence)","domain_boundaries":"K12-E280","source_organism":"Homo sapiens","plasmid_name":"pDEMO-KD","vector_backbone":"pET28b","cloning_sites":null,"antibiotic_resistance":"Kanamycin","tag_fusion":"His6-TEV","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"MGSSHHHHHHSSGENLYFQGSRELVLMTVRYDYKKLHSLLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQRKAPLVQMSKGNAEMLLSVVTIFPVNLDILR","sequence_length":290,"molecular_weight_kda":32.737,"extinction_coefficient":28880.0,"theoretical_pi":9.26,"cleavage_protease":"TEV","cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"42ed6e71-0eeb-4693-b95a-3f9f1781bd66"}',1);
INSERT INTO "audit_events" VALUES(3,'2026-10-18T17:13:28.854Z','physical_samples',1,'insert',NULL,'{"id":1,"sample_code":"DEMO001-STK01","sample_type":"Plasmid DNA","construct_id":1,"plate_id":null,"expression_batch_id":null,"pool_id":null,"label":"pDEMO-KD miniprep","amount_value":null,"amount_unit":null,"notes":"120 ng/µL","created_at":"2026-10-18T17:13:28Z","uid":"f04be5e3-40a3-4119-b4a6-19cf618be410"}',1);
INSERT INTO "audit_events" VALUES(4,'2026-10-18T17:13:28.862Z','reporting_metadata:constructs',1,'insert',NULL,'{"entity_type":"constructs","record_id":1,"revision":1,"fields_json":"{\"gene_name\": \"DEMO1\", \"ncbi_taxonomy_id\": \"9606\", \"localisation\": \"intracellular\", \"sequence_scope\": \"full_expressed\", \"coding_dna_sequence\": \"ATGGGCAGCAGCCATCATCATCATCATCATAGCAGCGGCGAAAACCTGTATTTTCAGGGCAGCCGTGAACTGGTGCTGATGACCGTGCGTTATGATTATAAAAAACTGCATAGCCTGCTGACCCCGAGCAGCATTCCGAGCCTGATTTGCGCGAAAGCGCGTGAAAGCCGTATTGCGAGCTATTTTATTTTTGAAGATGGCCAGGGCGTGGGCAGCGGCCCGCTGAAAGCGCCGGAACGTCTGCTGGAAGAAATTAACTGGAAATTTCCGCTGGAAGCGACCCCGGGCGGCATTCATCGTGGCTATCTGCTGCTGACCCGTCATCTGAGCCCGACCAAATGGATTGGCGTGCTGCAGACCCATCTGGTGATTCTGCTGAGCGCGCTGGATAGCCGTAGCGCGGTGTTTCTGTATTTTCGTCCGAAACATATTAACATTTATTGCACCTATCGTAAATTTATTTTTATTCCGGTGGTGCTGCAGCTGGGCATGGAACTGAGCATGCTGTTTATTAGCTATGGCCATGATGAAACCCAGGCGGCGAACATGTATAAAGTGATTAGCCTGGTGATTGGCGTGGATCAGTTTATTATTCTGAGCACCCTGAGCCATCTGATGTATGCGACCGAAGAAATTGTGAGCCGTATTTTTCCGAGCGTGCTGCAGATTGTGGTGGATGTGCATACCCCGATTGTGGCGATGCAGTATCTGGGCCGTGATCCGACCGGCAACATTGTGGCGCGTGCGATTCTGCTGGTGACCCGTAAAAGCGATCAGCGTAAAGCGCCGCTGGTGCAGATGAGCAAAGGCAACGCGGAAATGCTGCTGAGCGTGGTGACCATTTTTCCGGTGAACCTGGATATTCTGCGTTAA\", \"sequence_verified\": \"yes\", \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(5,'2026-10-18T17:13:28.867Z','plates',1,'insert',NULL,'{"id":1,"plate_id":"DEMO001-PL01","construct_id":1,"plate_type":"Transformation / selection plate","host_strain_id":1,"host":"BL21(DE3)","medium_id":5,"medium":"LB agar","prepared_date":null,"colony_source":null,"notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"780e7896-f89b-4a69-bb42-b4a076d3d42f"}',1);
INSERT INTO "audit_events" VALUES(6,'2026-10-18T17:13:28.867Z','physical_samples',2,'insert',NULL,'{"id":2,"sample_code":"DEMO001-PL01","sample_type":"Plate","construct_id":1,"plate_id":1,"expression_batch_id":null,"pool_id":null,"label":"DEMO001-PL01","amount_value":null,"amount_unit":null,"notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"c105d74a-be9a-44c6-b1c0-c5e64c293600"}',1);
INSERT INTO "audit_events" VALUES(7,'2026-10-18T17:13:28.873Z','expression_batches',1,'insert',NULL,'{"id":1,"expression_id":"DEMO001-E001","construct_id":1,"source_type":"Plate / colony","source_plate_id":1,"host_strain_id":1,"host":"BL21(DE3)","medium_id":1,"medium":"LB","culture_volume_l":0.05,"induction":"IPTG 1 mM","temperature_c":37.0,"harvest_date":"2026-09-14","notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"24a75513-4400-4cf7-ba9b-28eebdc14e12"}',1);
INSERT INTO "audit_events" VALUES(8,'2026-10-18T17:13:28.881Z','reporting_metadata:expressions',1,'insert',NULL,'{"entity_type":"expressions","record_id":1,"revision":1,"fields_json":"{\"expression_system\": \"bacterial\", \"scale\": \"small_scale_screen\", \"outcome\": \"insoluble\", \"failure_reason\": \"Strong band in the pellet, none in the cleared lysate.\", \"total_expression\": \"none\", \"expression_assay\": \"SDS-PAGE of total vs cleared lysate, Coomassie\", \"pre_induction_temperature_c\": 37.0, \"induction_od600\": 0.6, \"inducer\": \"IPTG\", \"inducer_concentration\": 1.0, \"inducer_unit\": \"mM\", \"agitation_rpm\": 220.0, \"vessel_type\": \"24-well block, 3 mL\", \"post_induction_h\": 4.0, \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(9,'2026-10-18T17:13:28.888Z','expression_batches',2,'insert',NULL,'{"id":2,"expression_id":"DEMO001-E002","construct_id":1,"source_type":"Plate / colony","source_plate_id":1,"host_strain_id":1,"host":"BL21(DE3)","medium_id":3,"medium":"TB","culture_volume_l":2.0,"induction":"IPTG 0.5 mM","temperature_c":18.0,"harvest_date":"2026-09-21","notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"303a6cbe-3108-49c5-8f05-de699a162b6e"}',1);
INSERT INTO "audit_events" VALUES(10,'2026-10-18T17:13:28.888Z','physical_samples',3,'insert',NULL,'{"id":3,"sample_code":"DEMO001-E002-PEL01","sample_type":"Expression pellet","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":null,"label":"Pellet tube 1","amount_value":12.4,"amount_unit":"g","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"a09e01dc-e38b-4cc8-936a-85dbd3f358d8"}',1);
INSERT INTO "audit_events" VALUES(11,'2026-10-18T17:13:28.889Z','physical_samples',4,'insert',NULL,'{"id":4,"sample_code":"DEMO001-E002-PEL02","sample_type":"Expression pellet","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":null,"label":"Pellet tube 2","amount_value":11.9,"amount_unit":"g","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"e9b1cce7-8cf4-4792-b139-ea702e518511"}',1);
INSERT INTO "audit_events" VALUES(12,'2026-10-18T17:13:28.898Z','reporting_metadata:expressions',2,'insert',NULL,'{"entity_type":"expressions","record_id":2,"revision":1,"fields_json":"{\"expression_system\": \"bacterial\", \"scale\": \"scale_up\", \"outcome\": \"success\", \"total_expression\": \"high\", \"expression_assay\": \"SDS-PAGE of cleared lysate\", \"medium_composition\": \"Terrific Broth, 0.4% glycerol\", \"pre_induction_temperature_c\": 37.0, \"induction_od600\": 0.8, \"inducer\": \"IPTG\", \"inducer_concentration\": 0.5, \"inducer_unit\": \"mM\", \"agitation_rpm\": 180.0, \"vessel_type\": \"2.5 L baffled flask, 1 L culture\", \"post_induction_h\": 16.0, \"lysis_buffer\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM\", \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(13,'2026-10-18T17:13:28.903Z','purifications',1,'insert',NULL,'{"id":1,"purification_id":"DEMO001-E002-PUR01","expression_batch_id":2,"source_pool_id":null,"purification_date":"2026-09-22","starting_material":"Pellet tube 1 (12.4 g)","workflow_summary":"Lysis → IMAC → TEV → SEC","notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"5cd3c206-3d4f-4a70-beac-57091d14ded6"}',1);
INSERT INTO "audit_events" VALUES(14,'2026-10-18T17:13:28.908Z','operations',1,'insert',NULL,'{"id":1,"purification_id":1,"operation_no":1,"operation_type":"Cell lysis","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"Cell lysis\",\"lysis_method\":\"Sonication\",\"instrument\":\"Sonics & Materials Vibra-Cell\",\"starting_volume_ml\":60,\"output\":\"Lysate\"}","created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"1bf1e68c-f451-49d1-9848-32975bcfd62f"}',1);
INSERT INTO "audit_events" VALUES(15,'2026-10-18T17:13:28.914Z','operations',2,'insert',NULL,'{"id":2,"purification_id":1,"operation_no":2,"operation_type":"Centrifugation","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"Centrifugation\",\"centrifugation_purpose\":\"Clarification\",\"centrifuge_name\":\"Beckman Coulter Avanti J-15R\",\"rcf_xg\":40000,\"duration_min\":45,\"temperature_c\":4}","created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"3b514c9e-4052-4afc-bd15-d242b6769c05"}',1);
INSERT INTO "audit_events" VALUES(16,'2026-10-18T17:13:28.919Z','operations',3,'insert',NULL,'{"id":3,"purification_id":1,"operation_no":3,"operation_type":"FPLC chromatography","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"FPLC chromatography\",\"fplc_technique\":\"Affinity\",\"fplc_system\":\"ÄKTA Pure\",\"column_name\":\"HisTrap HP, 5 ml\",\"flow_rate_ml_min\":5,\"buffer_a\":\"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\",\"buffer_b\":\"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}","created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"c0eb4234-60a8-4582-b83b-1b27c90f0ed7"}',1);
INSERT INTO "audit_events" VALUES(17,'2026-10-18T17:13:28.933Z','reporting_metadata:operations',3,'insert',NULL,'{"entity_type":"operations","record_id":3,"revision":1,"fields_json":"{\"buffer_composition\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"output_target_mass_mg\": 38.0, \"measurement_method\": \"A280, ε = 28880 M⁻¹ cm⁻¹\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(18,'2026-10-18T17:13:28.941Z','operations',4,'insert',NULL,'{"id":4,"purification_id":1,"operation_no":4,"operation_type":"FPLC chromatography","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"FPLC chromatography\",\"fplc_technique\":\"Size-exclusion (SEC)\",\"fplc_system\":\"ÄKTA Pure\",\"column_name\":\"HiLoad 16/600 Superdex 200 pg\",\"flow_rate_ml_min\":1,\"buffer_a\":\"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}","created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"a4063e66-510e-4a5c-b9ec-9df1df2b7269"}',1);
INSERT INTO "audit_events" VALUES(19,'2026-10-18T17:13:28.954Z','reporting_metadata:operations',4,'insert',NULL,'{"entity_type":"operations","record_id":4,"revision":1,"fields_json":"{\"output_target_mass_mg\": 21.0, \"measurement_method\": \"A280, ε = 28880 M⁻¹ cm⁻¹\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(20,'2026-10-18T17:13:28.961Z','pools',1,'insert',NULL,'{"id":1,"pool_id":"DEMO001-E002-PUR01-P01","purification_id":1,"parent_pool_id":null,"source_operation_id":null,"label":"IMAC eluate","volume_ml":15.0,"concentration_mg_ml":2.5,"buffer":null,"status":"Used","destination":null,"notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"1b3a86dd-298f-4b56-b46b-b9b25ffc6476"}',1);
INSERT INTO "audit_events" VALUES(21,'2026-10-18T17:13:28.962Z','physical_samples',5,'insert',NULL,'{"id":5,"sample_code":"DEMO001-E002-PUR01-P01","sample_type":"Purification pool","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":1,"label":"IMAC eluate","amount_value":15.0,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"c86a99f6-1082-4f03-be31-452542a2cfd1"}',1);
INSERT INTO "audit_events" VALUES(22,'2026-10-18T17:13:28.971Z','pools',2,'insert',NULL,'{"id":2,"pool_id":"DEMO001-E002-PUR01-P02","purification_id":1,"parent_pool_id":1,"source_operation_id":null,"label":"SEC peak 2","volume_ml":3.5,"concentration_mg_ml":6.0,"buffer":"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM","status":"Stored","destination":null,"notes":null,"created_at":"2026-10-18T17:13:28Z","updated_at":"2026-10-18T17:13:28Z","uid":"c4a97c81-9292-441a-8033-2e38c78dfedb"}',1);
INSERT INTO "audit_events" VALUES(23,'2026-10-18T17:13:28.972Z','physical_samples',6,'insert',NULL,'{"id":6,"sample_code":"DEMO001-E002-PUR01-P02-A01","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 1","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"d191e485-6c51-46cc-923b-cd6cda088e1a"}',1);
INSERT INTO "audit_events" VALUES(24,'2026-10-18T17:13:28.972Z','physical_samples',7,'insert',NULL,'{"id":7,"sample_code":"DEMO001-E002-PUR01-P02-A02","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 2","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"a0b5a047-7bcb-481d-967c-9c57a65911fa"}',1);
INSERT INTO "audit_events" VALUES(25,'2026-10-18T17:13:28.972Z','physical_samples',8,'insert',NULL,'{"id":8,"sample_code":"DEMO001-E002-PUR01-P02-A03","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 3","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"5862f178-5f87-4837-aa57-e9d60bac6f7b"}',1);
INSERT INTO "audit_events" VALUES(26,'2026-10-18T17:13:28.972Z','physical_samples',9,'insert',NULL,'{"id":9,"sample_code":"DEMO001-E002-PUR01-P02-A04","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 4","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"91a3e17a-ec33-487d-8bd6-9f145747255b"}',1);
INSERT INTO "audit_events" VALUES(27,'2026-10-18T17:13:28.972Z','physical_samples',10,'insert',NULL,'{"id":10,"sample_code":"DEMO001-E002-PUR01-P02-A05","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 5","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"6a695141-31be-4861-b98a-b82aa5b20603"}',1);
INSERT INTO "audit_events" VALUES(28,'2026-10-18T17:13:28.972Z','physical_samples',11,'insert',NULL,'{"id":11,"sample_code":"DEMO001-E002-PUR01-P02-A06","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 6","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"89687aee-64a6-47da-9b1b-a6d5b80a04e0"}',1);
INSERT INTO "audit_events" VALUES(29,'2026-10-18T17:13:28.972Z','physical_samples',12,'insert',NULL,'{"id":12,"sample_code":"DEMO001-E002-PUR01-P02-A07","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 7","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-18T17:13:28Z","uid":"b5112f69-b25e-4fb0-98ef-19b922cdce6a"}',1);
INSERT INTO "audit_events" VALUES(30,'2026-10-18T17:13:28.981Z','reporting_metadata:pools',1,'insert',NULL,'{"entity_type":"pools","record_id":1,"revision":1,"fields_json":"{\"sample_role\": \"intermediate\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(31,'2026-10-18T17:13:28.989Z','reporting_metadata:pools',2,'insert',NULL,'{"entity_type":"pools","record_id":2,"revision":1,"fields_json":"{\"sample_role\": \"final\", \"purity_percent\": 95.0, \"purity_method\": \"SDS-PAGE densitometry\", \"purity_assessed_after_step\": \"SEC\", \"aggregation_status\": \"monodisperse\", \"tm_c\": 52.5, \"stability_method\": \"nanoDSF\", \"ms_identity_confirmed\": \"yes\", \"identity_method\": \"Intact mass MS\", \"identity_result\": \"confirmed\", \"concentration_method\": \"A280, ε = 28880 M⁻¹ cm⁻¹\", \"storage_temperature_c\": -80.0, \"buffer_composition\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(32,'2026-10-18T17:13:28.999Z','reporting_metadata:purifications',1,'insert',NULL,'{"entity_type":"purifications","record_id":1,"revision":1,"fields_json":"{\"outcome\": \"success\", \"purified\": \"yes\", \"purification_outcome_method\": \"SDS-PAGE, Coomassie\", \"right_size\": \"yes\", \"yield_method\": \"A280 of pooled IMAC eluate\", \"step2_yield_method\": \"A280 of SEC peak\", \"tag_removal\": \"TEV protease, overnight at 4 °C, reverse IMAC\", \"final_buffer_composition\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\", \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-18T17:13:28Z"}',1);
INSERT INTO "audit_events" VALUES(33,'2026-10-18T17:13:29.011Z','equipment_instances',1,'insert',NULL,'{"id":1,"equipment_model_id":1,"asset_tag":"CEN-01","display_name":"Floor centrifuge","serial_number":null,"storage_location_id":20,"status":"Active","notes":null,"last_service_date":null,"next_service_due":"2026-10-24","uid":"82a8fd6d-a8dc-4863-8d0f-bc1d4e3761ee"}',1);
INSERT INTO "audit_events" VALUES(34,'2026-10-18T17:13:29.016Z','equipment_instances',2,'insert',NULL,'{"id":2,"equipment_model_id":2,"asset_tag":"AKTA-01","display_name":"ÄKTA Pure 1","serial_number":null,"storage_location_id":20,"status":"Active","notes":null,"last_service_date":null,"next_service_due":"2027-03-21","uid":"ddadd960-77d2-43ac-b492-42f944b31591"}',1);
INSERT INTO "audit_events" VALUES(35,'2026-10-18T17:13:29.022Z','equipment_instances',3,'insert',NULL,'{"id":3,"equipment_model_id":22,"asset_tag":"SON-01","display_name":"Sonicator","serial_number":null,"storage_location_id":20,"status":"In repair","notes":null,"last_service_date":null,"next_service_due":null,"uid":"f7e7af4e-a193-4c21-ac5c-2e936f37d1fa"}',1);
INSERT INTO "audit_events" VALUES(36,'2026-10-18T17:13:29.036Z','column_instances',1,'insert',NULL,'{"id":1,"column_model_id":21,"asset_tag":"SEC-200-01","serial_number":null,"first_used_date":null,"run_count":41,"storage_location_id":21,"status":"Active","notes":null,"last_cleaned_date":"2026-09-22","uid":"09591c76-c6ac-45a8-b09b-497e6054a78f"}',1);
INSERT INTO "audit_events" VALUES(37,'2026-10-18T17:13:29.043Z','constructs',2,'insert',NULL,'{"id":2,"internal_id":"DEMO002","target_name":"Demo receptor ectodomain","description":"Synthetic demo record","domain_boundaries":"Q25-T410","source_organism":"Homo sapiens","plasmid_name":null,"vector_backbone":"pcDNA3.4","cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":"Twin-Strep","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"","sequence_length":null,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","uid":"60ce6377-9ab3-4835-9d8a-a4d8c0d6dc84"}',1);
INSERT INTO "audit_events" VALUES(38,'2026-10-18T17:13:29.051Z','reporting_metadata:constructs',2,'insert',NULL,'{"entity_type":"constructs","record_id":2,"revision":1,"fields_json":"{\"localisation\": \"secreted\", \"confidential\": \"yes\", \"sequence_scope\": \"unknown\"}","updated_at":"2026-10-18T17:13:29Z"}',1);
INSERT INTO "audit_events" VALUES(39,'2026-10-18T17:13:29.058Z','expression_batches',3,'insert',NULL,'{"id":3,"expression_id":"DEMO002-E001","construct_id":2,"source_type":"Other / direct","source_plate_id":null,"host_strain_id":11,"host":"Expi293F","medium_id":11,"medium":"Expi293 Expression Medium","culture_volume_l":0.5,"induction":null,"temperature_c":37.0,"harvest_date":"2026-10-02","notes":null,"created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","uid":"636c0f11-c936-456b-a8c7-25fa7d2ecdff"}',1);
INSERT INTO "audit_events" VALUES(40,'2026-10-18T17:13:29.070Z','reporting_metadata:expressions',3,'insert',NULL,'{"entity_type":"expressions","record_id":3,"revision":1,"fields_json":"{\"expression_system\": \"mammalian\", \"scale\": \"scale_up\", \"transfection_method\": \"ExpiFectamine, 1 µg DNA per mL\", \"cell_density_per_ml\": 3000000.0, \"agitation_rpm\": 125.0, \"vessel_type\": \"2 L shake flask\", \"post_induction_h\": 120.0, \"outcome\": \"not_assessed\"}","updated_at":"2026-10-18T17:13:29Z"}',1);
INSERT INTO "audit_events" VALUES(41,'2026-10-18T17:13:29.078Z','constructs',3,'insert',NULL,'{"id":3,"internal_id":"DEMO003","target_name":"Demo kinase domain, short boundaries","description":"Synthetic demo record (invented sequence)","domain_boundaries":"S30-L250","source_organism":"Homo sapiens","plasmid_name":null,"vector_backbone":"pET28b","cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":"Strep-tag II","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"MASWSHPQFEKGSGLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQ","sequence_length":234,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","uid":"89886d01-647c-4f09-9bf1-c1717cf8d638"}',1);
INSERT INTO "audit_events" VALUES(42,'2026-10-18T17:13:29.089Z','reporting_metadata:constructs',3,'insert',NULL,'{"entity_type":"constructs","record_id":3,"revision":1,"fields_json":"{\"sequence_scope\": \"full_expressed\", \"ncbi_taxonomy_id\": \"9606\"}","updated_at":"2026-10-18T17:13:29Z"}',1);
INSERT INTO "audit_events" VALUES(43,'2026-10-18T17:13:29.096Z','expression_batches',4,'insert',NULL,'{"id":4,"expression_id":"DEMO003-E001","construct_id":3,"source_type":null,"source_plate_id":null,"host_strain_id":1,"host":"BL21(DE3)","medium_id":3,"medium":"TB","culture_volume_l":0.05,"induction":"IPTG 0.2 mM","temperature_c":18.0,"harvest_date":"2026-09-30","notes":null,"created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","uid":"e25ef159-2972-4b11-98a5-84de6158ba71"}',1);
INSERT INTO "audit_events" VALUES(44,'2026-10-18T17:13:29.104Z','reporting_metadata:expressions',4,'insert',NULL,'{"entity_type":"expressions","record_id":4,"revision":1,"fields_json":"{\"expression_system\": \"bacterial\", \"scale\": \"small_scale_screen\", \"outcome\": \"success\", \"total_expression\": \"medium\", \"expression_assay\": \"SDS-PAGE of cleared lysate\", \"inducer\": \"IPTG\", \"inducer_concentration\": 0.2, \"inducer_unit\": \"mM\", \"pre_induction_temperature_c\": 37.0, \"post_induction_h\": 16.0, \"vessel_type\": \"24-well block, 3 mL\"}","updated_at":"2026-10-18T17:13:29Z"}',1);
INSERT INTO "audit_events" VALUES(45,'2026-10-18T17:13:29.135Z','protocols',1,'insert',NULL,'{"id":1,"uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","status":"draft","version":1,"purpose":"Written from purification DEMO001-E002-PUR01.","reference":"","steps_json":"[{\"uid\": \"16ea8c68-0615-461f-aa90-3c87777f3df0\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"270d8944-81d5-4558-891f-a2c90fa82d7d\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"3dbd31e5-427a-4085-82b4-f864ce9f8365\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"bb08a089-8232-45a0-83de-285cddd58716\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}',1);
INSERT INTO "audit_events" VALUES(46,'2026-10-18T17:13:29.144Z','protocols',1,'update','{"id":1,"uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","status":"draft","version":1,"purpose":"Written from purification DEMO001-E002-PUR01.","reference":"","steps_json":"[{\"uid\": \"16ea8c68-0615-461f-aa90-3c87777f3df0\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"270d8944-81d5-4558-891f-a2c90fa82d7d\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"3dbd31e5-427a-4085-82b4-f864ce9f8365\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"bb08a089-8232-45a0-83de-285cddd58716\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}','{"id":1,"uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","status":"established","version":1,"purpose":"His6-TEV kinase domains from E. coli, 1-4 L of culture. Synthetic demo record.","reference":"Demo SOP-001","steps_json":"[{\"uid\": \"16ea8c68-0615-461f-aa90-3c87777f3df0\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"270d8944-81d5-4558-891f-a2c90fa82d7d\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"3dbd31e5-427a-4085-82b4-f864ce9f8365\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}, {\"kind\": \"custom\", \"key\": \"\", \"label\": \"SDS-PAGE of IMAC fractions (gel image reference)\"}], \"materials\": [\"Imidazole 2 M stock, 50 mL\"], \"notes\": \"\"}, {\"uid\": \"bb08a089-8232-45a0-83de-285cddd58716\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}',1);
INSERT INTO "audit_events" VALUES(47,'2026-10-18T17:13:29.163Z','purifications',2,'insert',NULL,'{"id":2,"purification_id":"DEMO001-E002-PUR02","expression_batch_id":2,"source_pool_id":null,"purification_date":"2026-10-15","starting_material":null,"workflow_summary":"Cell lysis → Centrifugation → Affinity → Size-exclusion (SEC)","notes":null,"created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","uid":"4a51546a-6c9c-40eb-811a-85ffa0893714"}',1);
INSERT INTO "audit_events" VALUES(48,'2026-10-18T17:13:29.171Z','purification_plans',1,'insert',NULL,'{"id":1,"uid":"97a6b539-629a-427c-8da1-18240cd3acf6","purification_id":2,"mode":"protocol","protocol_uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","protocol_name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","protocol_version":1,"protocol_status":"established","steps_json":"[{\"uid\": \"13806a35-e902-4f46-89df-89d20fd79939\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"4c09c933-6a76-4679-b532-517a8f60dd72\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"161a68bd-c584-4a8c-a829-e8deddbbdc1b\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}, {\"kind\": \"custom\", \"key\": \"\", \"label\": \"SDS-PAGE of IMAC fractions (gel image reference)\"}], \"materials\": [\"Imidazole 2 M stock, 50 mL\"], \"notes\": \"\"}, {\"uid\": \"4495aa4c-a0ad-4f4a-850f-f0e1378d3ebc\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","notes":"","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}',1);
INSERT INTO "audit_events" VALUES(49,'2026-10-18T17:13:29.202Z','operations',5,'insert',NULL,'{"id":5,"purification_id":2,"operation_no":1,"operation_type":"Centrifugation","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":2,\"operation_type\":\"Centrifugation\",\"centrifugation_purpose\":\"Clarification\",\"centrifuge_name\":\"Beckman Coulter Avanti J-15R\",\"rcf_xg\":30000,\"duration_min\":45,\"temperature_c\":4,\"plan_step_uid\":\"4c09c933-6a76-4679-b532-517a8f60dd72\"}","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","uid":"38c3441d-1f35-4abe-a723-ee37ffc173bf"}',1);
INSERT INTO "audit_events" VALUES(50,'2026-10-18T17:13:29.208Z','purification_plans',1,'update','{"id":1,"uid":"97a6b539-629a-427c-8da1-18240cd3acf6","purification_id":2,"mode":"protocol","protocol_uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","protocol_name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","protocol_version":1,"protocol_status":"established","steps_json":"[{\"uid\": \"13806a35-e902-4f46-89df-89d20fd79939\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"4c09c933-6a76-4679-b532-517a8f60dd72\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"161a68bd-c584-4a8c-a829-e8deddbbdc1b\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}, {\"kind\": \"custom\", \"key\": \"\", \"label\": \"SDS-PAGE of IMAC fractions (gel image reference)\"}], \"materials\": [\"Imidazole 2 M stock, 50 mL\"], \"notes\": \"\"}, {\"uid\": \"4495aa4c-a0ad-4f4a-850f-f0e1378d3ebc\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","notes":"","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}','{"id":1,"uid":"97a6b539-629a-427c-8da1-18240cd3acf6","purification_id":2,"mode":"protocol","protocol_uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","protocol_name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","protocol_version":1,"protocol_status":"established","steps_json":"[{\"uid\": \"13806a35-e902-4f46-89df-89d20fd79939\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"4c09c933-6a76-4679-b532-517a8f60dd72\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\", \"deviation_note\": \"Other rotor\"}, {\"uid\": \"161a68bd-c584-4a8c-a829-e8deddbbdc1b\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}, {\"kind\": \"custom\", \"key\": \"\", \"label\": \"SDS-PAGE of IMAC fractions (gel image reference)\"}], \"materials\": [\"Imidazole 2 M stock, 50 mL\"], \"notes\": \"\"}, {\"uid\": \"4495aa4c-a0ad-4f4a-850f-f0e1378d3ebc\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","notes":"","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}',1);
INSERT INTO "audit_events" VALUES(51,'2026-10-18T17:13:29.291Z','protocols',1,'update','{"id":1,"uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","status":"established","version":1,"purpose":"His6-TEV kinase domains from E. coli, 1-4 L of culture. Synthetic demo record.","reference":"Demo SOP-001","steps_json":"[{\"uid\": \"16ea8c68-0615-461f-aa90-3c87777f3df0\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"270d8944-81d5-4558-891f-a2c90fa82d7d\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"3dbd31e5-427a-4085-82b4-f864ce9f8365\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}, {\"kind\": \"custom\", \"key\": \"\", \"label\": \"SDS-PAGE of IMAC fractions (gel image reference)\"}], \"materials\": [\"Imidazole 2 M stock, 50 mL\"], \"notes\": \"\"}, {\"uid\": \"bb08a089-8232-45a0-83de-285cddd58716\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 1.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}','{"id":1,"uid":"a18cb6ae-1904-46d2-8620-1daaa5fee5c3","name":"Demo: His6-TEV kinase domain (lysis, IMAC, SEC)","status":"established","version":1,"purpose":"His6-TEV kinase domains from E. coli, 1-4 L of culture. Synthetic demo record.","reference":"Demo SOP-001","steps_json":"[{\"uid\": \"16ea8c68-0615-461f-aa90-3c87777f3df0\", \"type\": \"Cell lysis\", \"name\": \"Cell lysis\", \"defaults\": {\"lysis_method\": \"Sonication\", \"instrument\": \"Sonics & Materials Vibra-Cell\", \"starting_volume_ml\": 60}, \"record\": [{\"kind\": \"field\", \"key\": \"lysis_method\", \"label\": \"Lysis method\"}, {\"kind\": \"field\", \"key\": \"starting_volume_ml\", \"label\": \"Starting / suspension volume (mL)\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"270d8944-81d5-4558-891f-a2c90fa82d7d\", \"type\": \"Centrifugation\", \"name\": \"Centrifugation\", \"defaults\": {\"centrifugation_purpose\": \"Clarification\", \"centrifuge_name\": \"Beckman Coulter Avanti J-15R\", \"rcf_xg\": 40000, \"duration_min\": 45, \"temperature_c\": 4}, \"record\": [{\"kind\": \"field\", \"key\": \"rcf_xg\", \"label\": \"RCF (\\u00d7 g)\"}, {\"kind\": \"field\", \"key\": \"duration_min\", \"label\": \"Duration (min)\"}, {\"kind\": \"field\", \"key\": \"temperature_c\", \"label\": \"Temperature (\\u00b0C)\"}], \"materials\": [], \"notes\": \"\"}, {\"uid\": \"3dbd31e5-427a-4085-82b4-f864ce9f8365\", \"type\": \"FPLC chromatography\", \"name\": \"Affinity\", \"defaults\": {\"fplc_technique\": \"Affinity\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HisTrap HP, 5 ml\", \"flow_rate_ml_min\": 5.0, \"buffer_a\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"buffer_b\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}, {\"kind\": \"custom\", \"key\": \"\", \"label\": \"SDS-PAGE of IMAC fractions (gel image reference)\"}], \"materials\": [\"Imidazole 2 M stock, 50 mL\"], \"notes\": \"\"}, {\"uid\": \"bb08a089-8232-45a0-83de-285cddd58716\", \"type\": \"FPLC chromatography\", \"name\": \"Size-exclusion (SEC)\", \"defaults\": {\"fplc_technique\": \"Size-exclusion (SEC)\", \"fplc_system\": \"\\u00c4KTA Pure\", \"column_name\": \"HiLoad 16/600 Superdex 200 pg\", \"flow_rate_ml_min\": 0.8, \"buffer_a\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}, \"record\": [{\"kind\": \"field\", \"key\": \"column_name\", \"label\": \"Column\"}, {\"kind\": \"field\", \"key\": \"buffer_a\", \"label\": \"Buffer (A)\"}, {\"kind\": \"field\", \"key\": \"fractions\", \"label\": \"Fractions pooled\"}, {\"kind\": \"file\", \"key\": \"run_file\", \"label\": \"Run file from the instrument (chromatogram)\"}, {\"kind\": \"expert\", \"key\": \"output_target_mass_mg\", \"label\": \"Protein after this step (mg, EXPERT)\"}, {\"kind\": \"expert\", \"key\": \"measurement_method\", \"label\": \"How the amount was measured (EXPERT)\"}], \"materials\": [], \"notes\": \"\"}]","final_json":"[\"final_pool\", \"final_volume\", \"final_concentration\", \"final_buffer\", \"final_purity\"]","created_at":"2026-10-18T17:13:29Z","updated_at":"2026-10-18T17:13:29Z","created_by_uid":"48a0b646-0a78-4b12-9027-0f67d0affa66","created_by_name":"Josiah Carberry (ORCID test record)"}',1);
CREATE TABLE buffer_exchange_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    exchange_method TEXT,
    source_buffer TEXT,
    destination_buffer TEXT,
    device TEXT,
    mwco_kda REAL,
    starting_volume_ml REAL,
    exchange_cycles INTEGER,
    output TEXT
);
CREATE TABLE centrifugation_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    purpose TEXT,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    rotor_model_id INTEGER REFERENCES rotor_models(id),
    rcf_xg REAL,
    rpm REAL,
    temperature_c REAL,
    duration_min REAL,
    starting_volume_ml REAL,
    final_volume_ml REAL,
    concentrator_device TEXT,
    mwco_kda REAL,
    collection TEXT
);
INSERT INTO "centrifugation_operations" VALUES(2,'Clarification',1,NULL,NULL,40000.0,NULL,4.0,45.0,NULL,NULL,NULL,NULL,NULL);
INSERT INTO "centrifugation_operations" VALUES(5,'Clarification',1,1,NULL,30000.0,NULL,4.0,45.0,NULL,NULL,NULL,NULL,NULL);
CREATE TABLE chemicals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    synonyms TEXT,
    chebi_id TEXT,
    pubchem_cid TEXT,
    notes TEXT
);
INSERT INTO "chemicals" VALUES(1,'HEPES',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(2,'Tris','Tris-HCl; Tris base; Trizma; tris(hydroxymethyl)aminomethane',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(3,'NaCl','sodium chloride',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(4,'KCl','potassium chloride',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(5,'Glycerol','GLY',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(6,'Imidazole',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(7,'TCEP','TCEP-HCl; tris(2-carboxyethyl)phosphine',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(8,'DTT','dithiothreitol',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(9,'β-mercaptoethanol','BME; 2-mercaptoethanol; beta-mercaptoethanol',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(10,'EDTA',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(11,'MgCl2','magnesium chloride',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(12,'MES',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(13,'Sodium phosphate','NaPi',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(14,'Potassium phosphate','KPi',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(15,'L-Arginine','arginine; Arg',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(16,'Sucrose',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(17,'Triton X-100',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(18,'Tween 20','polysorbate 20',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(19,'DDM','n-dodecyl-β-D-maltoside; dodecyl maltoside',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(20,'CHAPS',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(21,'Urea',NULL,NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(22,'Guanidine hydrochloride','GdnHCl; guanidinium chloride',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(23,'Glutathione','GSH; reduced glutathione',NULL,NULL,NULL);
INSERT INTO "chemicals" VALUES(24,'ZnCl2','zinc chloride',NULL,NULL,NULL);
CREATE TABLE column_instances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    column_model_id INTEGER NOT NULL REFERENCES column_models(id),
    asset_tag TEXT,
    serial_number TEXT,
    first_used_date TEXT,
    run_count INTEGER NOT NULL DEFAULT 0,
    storage_location_id INTEGER REFERENCES storage_locations(id),
    status TEXT DEFAULT 'Active',
    notes TEXT, "last_cleaned_date" TEXT, "uid" TEXT,
    UNIQUE(asset_tag)
);
INSERT INTO "column_instances" VALUES(1,21,'SEC-200-01',NULL,NULL,41,21,'Active',NULL,'2026-09-22','09591c76-c6ac-45a8-b09b-497e6054a78f');
CREATE TABLE column_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    technique_id INTEGER REFERENCES separation_techniques(id),
    name TEXT NOT NULL,
    legacy_brand TEXT,
    product_family TEXT,
    product_code TEXT,
    column_volume_ml REAL,
    recommended_flow_ml_min REAL,
    max_flow_ml_min REAL,
    pressure_reference_mpa REAL,
    pressure_reference_type TEXT,
    particle_size_um REAL,
    bed_dimensions TEXT,
    media_name TEXT,
    molecular_weight_range TEXT,
    ph_range TEXT,
    source_note TEXT,
    notes TEXT,
    UNIQUE(manufacturer_id, name)
);
INSERT INTO "column_models" VALUES(1,1,1,'HisTrap HP, 1 ml','GE Healthcare Life Sciences',NULL,'17-5247-01',1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,'Ni Sepharose High Performance',NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(2,1,1,'HisTrap HP, 5 ml','GE Healthcare Life Sciences',NULL,'17-5248-02',5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,'Ni Sepharose High Performance',NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(3,1,1,'HisTrap IMAC FF, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(4,1,1,'HisTrap IMAC FF, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(5,1,1,'StrepTrap HP, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(6,1,1,'StrepTrap HP, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(7,1,1,'MBPTrap HP, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(8,1,1,'MBPTrap HP, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(9,1,1,'HiTrap Protein A HP, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,0.5,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(10,1,1,'HiTrap Protein A HP, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,2.5,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(11,1,2,'HiTrap Q HP, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(12,1,2,'HiTrap Q HP, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(13,1,2,'HiTrap SP HP, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(14,1,2,'HiTrap SP HP, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(15,1,2,'Mono Q 5/50 GL','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,3.0,4.0,'maximum pressure over column',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(16,1,2,'Mono S 5/50 GL','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,3.0,4.0,'maximum pressure over column',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(17,1,3,'Superdex 75 Increase 10/300 GL','GE Healthcare Life Sciences',NULL,'29148721',24.0,0.8,1.6,3.0,'typical pressure drop at max flow',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(18,1,3,'Superdex 200 Increase 10/300 GL','GE Healthcare Life Sciences',NULL,'28990944',24.0,0.75,1.8,3.0,'typical pressure drop at max flow',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(19,1,3,'Superose 6 Increase 10/300 GL','GE Healthcare Life Sciences',NULL,NULL,24.0,0.5,1.0,3.0,'pressure reference',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(20,1,3,'HiLoad 16/600 Superdex 75 pg','GE Healthcare Life Sciences',NULL,'28989333',120.0,1.0,1.7,0.3,'maximum operating pressure',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(21,1,3,'HiLoad 16/600 Superdex 200 pg','GE Healthcare Life Sciences',NULL,'28989335',120.0,1.0,1.7,0.3,'maximum operating pressure',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(22,1,4,'HiTrap Desalting, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,5.0,0.5,'reference / verify installed column',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(23,1,4,'HiPrep 26/10 Desalting','GE Healthcare Life Sciences',NULL,'17508701',53.0,10.0,15.0,0.15,'operating pressure reference',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(24,1,5,'HiTrap Phenyl HP, 1 ml','GE Healthcare Life Sciences',NULL,NULL,1.0,1.0,4.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
INSERT INTO "column_models" VALUES(25,1,5,'HiTrap Phenyl HP, 5 ml','GE Healthcare Life Sciences',NULL,NULL,5.0,5.0,20.0,0.5,'hardware limit',NULL,NULL,NULL,NULL,NULL,'Reference catalogue value. Imported UNICORN column metadata should take precedence for an executed run.',NULL);
CREATE TABLE constructs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internal_id TEXT NOT NULL UNIQUE,
    target_name TEXT NOT NULL,
    description TEXT,
    domain_boundaries TEXT,
    source_organism TEXT,
    plasmid_name TEXT,
    vector_backbone TEXT,
    cloning_sites TEXT,
    antibiotic_resistance TEXT,
    tag_fusion TEXT,
    n_terminal_sequence TEXT,
    c_terminal_sequence TEXT,
    sequence TEXT,
    sequence_length INTEGER,
    molecular_weight_kda REAL,
    extinction_coefficient REAL,
    theoretical_pi REAL,
    cleavage_protease TEXT,
    cleavage_site TEXT,
    processing_notes TEXT,
    client TEXT,
    project TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
, "uid" TEXT);
INSERT INTO "constructs" VALUES(1,'DEMO001','Demo kinase domain','Synthetic demo record (invented sequence)','K12-E280','Homo sapiens','pDEMO-KD','pET28b',NULL,'Kanamycin','His6-TEV',NULL,NULL,'MGSSHHHHHHSSGENLYFQGSRELVLMTVRYDYKKLHSLLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQRKAPLVQMSKGNAEMLLSVVTIFPVNLDILR',290,32.737,28880.0,9.26,'TEV',NULL,NULL,NULL,'Demo',NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','42ed6e71-0eeb-4693-b95a-3f9f1781bd66');
INSERT INTO "constructs" VALUES(2,'DEMO002','Demo receptor ectodomain','Synthetic demo record','Q25-T410','Homo sapiens',NULL,'pcDNA3.4',NULL,NULL,'Twin-Strep',NULL,NULL,'',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Demo',NULL,'2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','60ce6377-9ab3-4835-9d8a-a4d8c0d6dc84');
INSERT INTO "constructs" VALUES(3,'DEMO003','Demo kinase domain, short boundaries','Synthetic demo record (invented sequence)','S30-L250','Homo sapiens',NULL,'pET28b',NULL,NULL,'Strep-tag II',NULL,NULL,'MASWSHPQFEKGSGLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQ',234,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Demo',NULL,'2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','89886d01-647c-4f09-9bf1-c1717cf8d638');
CREATE TABLE equipment_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT
);
INSERT INTO "equipment_categories" VALUES(1,'Centrifuge',NULL);
INSERT INTO "equipment_categories" VALUES(2,'FPLC system',NULL);
INSERT INTO "equipment_categories" VALUES(3,'Spectrophotometer',NULL);
INSERT INTO "equipment_categories" VALUES(4,'Sonicator',NULL);
INSERT INTO "equipment_categories" VALUES(5,'Homogeniser',NULL);
INSERT INTO "equipment_categories" VALUES(6,'DLS instrument',NULL);
INSERT INTO "equipment_categories" VALUES(7,'Gel electrophoresis system',NULL);
CREATE TABLE equipment_instances (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_model_id INTEGER NOT NULL REFERENCES equipment_models(id),
    asset_tag TEXT,
    display_name TEXT,
    serial_number TEXT,
    storage_location_id INTEGER REFERENCES storage_locations(id),
    status TEXT DEFAULT 'Active',
    notes TEXT, "last_service_date" TEXT, "next_service_due" TEXT, "uid" TEXT,
    UNIQUE(asset_tag)
);
INSERT INTO "equipment_instances" VALUES(1,1,'CEN-01','Floor centrifuge',NULL,20,'Active',NULL,NULL,'2026-10-24','82a8fd6d-a8dc-4863-8d0f-bc1d4e3761ee');
INSERT INTO "equipment_instances" VALUES(2,2,'AKTA-01','ÄKTA Pure 1',NULL,20,'Active',NULL,NULL,'2027-03-21','ddadd960-77d2-43ac-b492-42f944b31591');
INSERT INTO "equipment_instances" VALUES(3,22,'SON-01','Sonicator',NULL,20,'In repair',NULL,NULL,NULL,'f7e7af4e-a193-4c21-ac5c-2e936f37d1fa');
CREATE TABLE equipment_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    category_id INTEGER NOT NULL REFERENCES equipment_categories(id),
    model_name TEXT NOT NULL,
    legacy_brand TEXT,
    product_code TEXT,
    specifications_json TEXT NOT NULL DEFAULT '{}',
    notes TEXT,
    UNIQUE(manufacturer_id, category_id, model_name)
);
INSERT INTO "equipment_models" VALUES(1,2,1,'Avanti J-15R',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(2,1,2,'ÄKTA Pure','GE Healthcare Life Sciences',NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(3,1,2,'ÄKTA Avant','GE Healthcare Life Sciences',NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(4,1,2,'ÄKTA Start','GE Healthcare Life Sciences',NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(5,1,2,'ÄKTA Explorer','GE Healthcare Life Sciences',NULL,'{"legacy":true}',NULL);
INSERT INTO "equipment_models" VALUES(6,1,2,'ÄKTA go',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(7,1,2,'ÄKTAprime plus','GE Healthcare Life Sciences',NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(8,1,2,'ÄKTA purifier','GE Healthcare Life Sciences',NULL,'{"legacy":true}',NULL);
INSERT INTO "equipment_models" VALUES(9,11,2,'NGC Quest',NULL,NULL,'{"software":"ChromLab"}',NULL);
INSERT INTO "equipment_models" VALUES(10,11,2,'NGC Scout',NULL,NULL,'{"software":"ChromLab"}',NULL);
INSERT INTO "equipment_models" VALUES(11,11,2,'NGC Discover',NULL,NULL,'{"software":"ChromLab"}',NULL);
INSERT INTO "equipment_models" VALUES(12,11,2,'NGC Discover Pro',NULL,NULL,'{"software":"ChromLab"}',NULL);
INSERT INTO "equipment_models" VALUES(13,11,2,'BioLogic DuoFlow',NULL,NULL,'{"legacy":true}',NULL);
INSERT INTO "equipment_models" VALUES(14,12,2,'AZURA Bio lab system',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(15,12,2,'AZURA Bio purification system',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(16,3,3,'NanoDrop One',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(17,3,3,'NanoDrop 2000 / 2000c',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(18,4,3,'BioSpectrometer',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(19,5,3,'DS-11 / DS-11 FX+',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(20,6,3,'NanoPhotometer N60 / NP80',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(21,7,5,'EmulsiFlex-C5',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(22,8,4,'Vibra-Cell',NULL,NULL,'{}',NULL);
CREATE TABLE equipment_rotor_compatibility (
    equipment_model_id INTEGER NOT NULL REFERENCES equipment_models(id) ON DELETE CASCADE,
    rotor_model_id INTEGER NOT NULL REFERENCES rotor_models(id) ON DELETE CASCADE,
    PRIMARY KEY(equipment_model_id, rotor_model_id)
);
INSERT INTO "equipment_rotor_compatibility" VALUES(1,1);
CREATE TABLE experiment_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    purification_id INTEGER REFERENCES purifications(id) ON DELETE SET NULL,
    purification_uid TEXT NOT NULL,
    purification_code TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    created_at TEXT NOT NULL,
    author_uid TEXT,
    author_name TEXT NOT NULL,
    author_orcid TEXT,
    authenticated INTEGER NOT NULL DEFAULT 0,
    reason TEXT,
    app_version TEXT NOT NULL,
    report_format INTEGER NOT NULL,
    data_json TEXT NOT NULL,
    data_sha256 TEXT NOT NULL,
    body_html TEXT NOT NULL,
    body_sha256 TEXT NOT NULL,
    previous_sha256 TEXT,
    record_sha256 TEXT NOT NULL UNIQUE,
    reviewed_by_uid TEXT,
    reviewed_by_name TEXT,
    reviewed_by_orcid TEXT,
    reviewed_at TEXT,
    review_note TEXT,
    review_sha256 TEXT,
    UNIQUE(purification_uid, version)
);
INSERT INTO "experiment_reports" VALUES(1,'98129f3f-dca0-4ef1-ad7d-6181bba94ef3',2,'4a51546a-6c9c-40eb-811a-85ffa0893714','DEMO001-E002-PUR02',1,'2026-10-18T17:13:29Z','48a0b646-0a78-4b12-9027-0f67d0affa66','Josiah Carberry (ORCID test record)','0000-0002-1825-0097',0,NULL,'0.6.0',1,'{"construct":{"antibiotic_resistance":"Kanamycin","cleavage_protease":"TEV","description":"Synthetic demo record (invented sequence)","domain_boundaries":"K12-E280","expert":{"coding_dna_sequence":"ATGGGCAGCAGCCATCATCATCATCATCATAGCAGCGGCGAAAACCTGTATTTTCAGGGCAGCCGTGAACTGGTGCTGATGACCGTGCGTTATGATTATAAAAAACTGCATAGCCTGCTGACCCCGAGCAGCATTCCGAGCCTGATTTGCGCGAAAGCGCGTGAAAGCCGTATTGCGAGCTATTTTATTTTTGAAGATGGCCAGGGCGTGGGCAGCGGCCCGCTGAAAGCGCCGGAACGTCTGCTGGAAGAAATTAACTGGAAATTTCCGCTGGAAGCGACCCCGGGCGGCATTCATCGTGGCTATCTGCTGCTGACCCGTCATCTGAGCCCGACCAAATGGATTGGCGTGCTGCAGACCCATCTGGTGATTCTGCTGAGCGCGCTGGATAGCCGTAGCGCGGTGTTTCTGTATTTTCGTCCGAAACATATTAACATTTATTGCACCTATCGTAAATTTATTTTTATTCCGGTGGTGCTGCAGCTGGGCATGGAACTGAGCATGCTGTTTATTAGCTATGGCCATGATGAAACCCAGGCGGCGAACATGTATAAAGTGATTAGCCTGGTGATTGGCGTGGATCAGTTTATTATTCTGAGCACCCTGAGCCATCTGATGTATGCGACCGAAGAAATTGTGAGCCGTATTTTTCCGAGCGTGCTGCAGATTGTGGTGGATGTGCATACCCCGATTGTGGCGATGCAGTATCTGGGCCGTGATCCGACCGGCAACATTGTGGCGCGTGCGATTCTGCTGGTGACCCGTAAAAGCGATCAGCGTAAAGCGCCGCTGGTGCAGATGAGCAAAGGCAACGCGGAAATGCTGCTGAGCGTGGTGACCATTTTTCCGGTGAACCTGGATATTCTGCGTTAA","gene_name":"DEMO1","localisation":"intracellular","ncbi_taxonomy_id":"9606","recorded_by":"Josiah Carberry (ORCID test record)","sequence_scope":"full_expressed","sequence_verified":"yes"},"extinction_coefficient":28880.0,"internal_id":"DEMO001","molecular_weight_kda":32.737,"plasmid_name":"pDEMO-KD","project":"Demo","sequence":"MGSSHHHHHHSSGENLYFQGSRELVLMTVRYDYKKLHSLLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQRKAPLVQMSKGNAEMLLSVVTIFPVNLDILR","sequence_length":290,"source_organism":"Homo sapiens","tag_fusion":"His6-TEV","target_name":"Demo kinase domain","theoretical_pi":9.26,"vector_backbone":"pET28b"},"expression":{"antibiotic":"Kanamycin","antibiotics":[{"concentration":50.0,"name":"Kanamycin","unit":"µg/mL"}],"culture_volume_l":2.0,"expert":{"agitation_rpm":180.0,"expression_assay":"SDS-PAGE of cleared lysate","expression_system":"bacterial","inducer":"IPTG","inducer_concentration":0.5,"inducer_unit":"mM","induction_od600":0.8,"lysis_buffer":"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM","medium_composition":"Terrific Broth, 0.4% glycerol","outcome":"success","post_induction_h":16.0,"pre_induction_temperature_c":37.0,"recorded_by":"Josiah Carberry (ORCID test record)","scale":"scale_up","total_expression":"high","vessel_type":"2.5 L baffled flask, 1 L culture"},"expression_id":"DEMO001-E002","harvest_date":"2026-09-21","host":"BL21(DE3)","induction":"IPTG 0.5 mM","medium":"TB","pellet_mass_total_g":24.3,"pellet_masses_g":[12.4,11.9],"pellet_tube_count":2,"source_plate_code":"DEMO001-PL01","source_type":"Plate / colony","starter_cultures":[{"growth_time_h":16.0,"host":"BL21(DE3)","inoculum_used_ml":20.0,"medium":"LB","notes":null,"source":"Plate / colony","temperature_c":37.0,"volume_ml":50.0}],"temperature_c":18.0,"uid":"303a6cbe-3108-49c5-8f05-de699a162b6e"},"files":[],"format":1,"lab":{"database_uid":"a92abeec-d93e-43af-847c-480f6185f7b4"},"pools":[],"purification":{"code":"DEMO001-E002-PUR02","date":"2026-10-15","uid":"4a51546a-6c9c-40eb-811a-85ffa0893714","workflow_summary":"Cell lysis → Centrifugation → Affinity → Size-exclusion (SEC)"},"steps":[{"details":{"centrifugation_purpose":"Clarification","centrifuge_name":"Beckman Coulter Avanti J-15R","duration_min":45,"plan_step_uid":"4c09c933-6a76-4679-b532-517a8f60dd72","rcf_xg":30000,"temperature_c":4},"expert":{},"name":"","no":1,"notes":"","type":"Centrifugation","uid":"38c3441d-1f35-4abe-a723-ee37ffc173bf"}],"yield":{"issue":"Mark the final output pool(s) to calculate yield."}}','3fdb2e3c3816bf1f6a605f6fb4bf35e3ea0c60a4a0986c117bf5164f35459bff','<header class="r-head">
<div class="kicker">Experiment report · version 1</div>
<h1>Demo kinase domain <span class="code">DEMO001-E002-PUR02</span></h1>
<table class="kv"><tr><th>Construct</th><td>DEMO001</td></tr><tr><th>Expression batch</th><td>DEMO001-E002</td></tr><tr><th>Purification date</th><td>2026-10-15</td></tr><tr><th>Report frozen</th><td>2026-10-18 17:13:29 UTC</td></tr><tr><th>Author</th><td>Josiah Carberry (ORCID test record) (ORCID 0000-0002-1825-0097)</td></tr><tr><th>Author identified by</th><td>name chosen on this computer (attribution, not a sign-in)</td></tr><tr><th>Persistent ID</th><td>4a51546a-6c9c-40eb-811a-85ffa0893714</td></tr></table>
</header>
<section><h2>1. Summary</h2><p>Construct DEMO001 (Demo kinase domain), residues K12-E280, from Homo sapiens, in pDEMO-KD (pET28b), with His6-TEV (cleavable by TEV). The expressed protein has 290 residues, 32.74 kDa, ε280 28880 M⁻¹ cm⁻¹, pI 9.26.</p><p>It was expressed (batch DEMO001-E002) in BL21(DE3) in TB medium (2 L, Kanamycin) at 18 °C after induction with IPTG 0.5 mM and harvested on 2026-09-21. The pellet weighed 24.3 g in 2 tubes. EXPERT template: E. coli, scale-up.</p><p>Purification DEMO001-E002-PUR02 on 2026-10-15. It had 1 step, listed below.</p><ol class="steps"><li>Clarification by centrifugation at 30000 × g for 45 min at 4 °C in a Beckman Coulter Avanti J-15R.</li></ol></section>
<section><h2>2. Construct</h2>
<table class="kv"><tr><th>Construct</th><td>DEMO001</td></tr><tr><th>Target</th><td>Demo kinase domain</td></tr><tr><th>Description</th><td>Synthetic demo record (invented sequence)</td></tr><tr><th>Boundaries</th><td>K12-E280</td></tr><tr><th>Source organism</th><td>Homo sapiens</td></tr><tr><th>Plasmid</th><td>pDEMO-KD</td></tr><tr><th>Vector</th><td>pET28b</td></tr><tr><th>Resistance</th><td>Kanamycin</td></tr><tr><th>Tags / fusion</th><td>His6-TEV</td></tr><tr><th>Cleavage protease</th><td>TEV</td></tr><tr><th>Length (aa)</th><td>290</td></tr><tr><th>MW (kDa)</th><td>32.74</td></tr><tr><th>ε280 (M⁻¹ cm⁻¹)</th><td>28880</td></tr><tr><th>pI</th><td>9.26</td></tr><tr><th>Project</th><td>Demo</td></tr></table>
<h4>Expressed sequence (290 aa)</h4><p class="seq">MGSSHHHHHH SSGENLYFQG SRELVLMTVR YDYKKLHSLL TPSSIPSLIC AKARESRIAS YFIFEDGQGV GSGPLKAPER LLEEINWKFP LEATPGGIHR GYLLLTRHLS PTKWIGVLQT HLVILLSALD SRSAVFLYFR PKHINIYCTY RKFIFIPVVL QLGMELSMLF ISYGHDETQA ANMYKVISLV IGVDQFIILS TLSHLMYATE EIVSRIFPSV LQIVVDVHTP IVAMQYLGRD PTGNIVARAI LLVTRKSDQR KAPLVQMSKG NAEMLLSVVT IFPVNLDILR</p>
<h4>EXPERT details</h4><table class="kv"><tr><th>Gene name (HGNC)</th><td>DEMO1</td></tr><tr><th>NCBI taxonomy identifier</th><td>9606</td></tr><tr><th>Predicted protein localisation</th><td>intracellular</td></tr><tr><th>Amino-acid sequence above represents</th><td>full expressed</td></tr><tr><th>Coding DNA incl. tags and stop codon</th><td class="seq">ATGGGCAGCAGCCATCATCATCATCATCATAGCAGCGGCGAAAACCTGTATTTTCAGGGCAGCCGTGAACTGGTGCTGATGACCGTGCGTTATGATTATAAAAAACTGCATAGCCTGCTGACCCCGAGCAGCATTCCGAGCCTGATTTGCGCGAAAGCGCGTGAAAGCCGTATTGCGAGCTATTTTATTTTTGAAGATGGCCAGGGCGTGGGCAGCGGCCCGCTGAAAGCGCCGGAACGTCTGCTGGAAGAAATTAACTGGAAATTTCCGCTGGAAGCGACCCCGGGCGGCATTCATCGTGGCTATCTGCTGCTGACCCGTCATCTGAGCCCGACCAAATGGATTGGCGTGCTGCAGACCCATCTGGTGATTCTGCTGAGCGCGCTGGATAGCCGTAGCGCGGTGTTTCTGTATTTTCGTCCGAAACATATTAACATTTATTGCACCTATCGTAAATTTATTTTTATTCCGGTGGTGCTGCAGCTGGGCATGGAACTGAGCATGCTGTTTATTAGCTATGGCCATGATGAAACCCAGGCGGCGAACATGTATAAAGTGATTAGCCTGGTGATTGGCGTGGATCAGTTTATTATTCTGAGCACCCTGAGCCATCTGATGTATGCGACCGAAGAAATTGTGAGCCGTATTTTTCCGAGCGTGCTGCAGATTGTGGTGGATGTGCATACCCCGATTGTGGCGATGCAGTATCTGGGCCGTGATCCGACCGGCAACATTGTGGCGCGTGCGATTCTGCTGGTGACCCGTAAAAGCGATCAGCGTAAAGCGCCGCTGGTGCAGATGAGCAAAGGCAACGCGGAAATGCTGCTGAGCGTGGTGACCATTTTTCCGGTGAACCTGGATATTCTGCGTTAA</td></tr><tr><th>Sequence verified</th><td>yes</td></tr><tr><th>Recorded by</th><td>Josiah Carberry (ORCID test record)</td></tr></table>
</section>
<section><h2>3. Expression</h2>
<table class="kv"><tr><th>Expression batch</th><td>DEMO001-E002</td></tr><tr><th>Started from</th><td>Plate / colony</td></tr><tr><th>Plate</th><td>DEMO001-PL01</td></tr><tr><th>Host</th><td>BL21(DE3)</td></tr><tr><th>Medium</th><td>TB</td></tr><tr><th>Culture volume (L)</th><td>2</td></tr><tr><th>Antibiotic</th><td>Kanamycin</td></tr><tr><th>Induction</th><td>IPTG 0.5 mM</td></tr><tr><th>Temperature (°C)</th><td>18</td></tr><tr><th>Harvested</th><td>2026-09-21</td></tr><tr><th>Pellet tubes</th><td>2</td></tr><tr><th>Pellet mass, total (g)</th><td>24.3</td></tr></table>
<table class="kv"><tr><th>Antibiotics</th><td>Kanamycin 50 µg/mL</td></tr></table>
<h4>Starter cultures</h4><table class="grid small"><tr><th>Host</th><th>Medium</th><th>Volume (mL)</th><th>Used (mL)</th><th>°C</th><th>Hours</th></tr><tr><td>BL21(DE3)</td><td>LB</td><td>50</td><td>20</td><td>37</td><td>16</td></tr></table>
<table class="kv"><tr><th>Pellet masses (g)</th><td>12.4, 11.9</td></tr></table>
<h4>EXPERT details</h4><table class="kv"><tr><th>Expression system</th><td>E. coli</td></tr><tr><th>Scale</th><td>scale-up</td></tr><tr><th>Experimental outcome</th><td>success</td></tr><tr><th>Soluble expression level</th><td>high</td></tr><tr><th>Expression / solubility assay</th><td>SDS-PAGE of cleared lysate</td></tr><tr><th>Medium composition</th><td>Terrific Broth, 0.4% glycerol</td></tr><tr><th>Temperature before induction (°C)</th><td>37</td></tr><tr><th>OD600 at induction</th><td>0.8</td></tr><tr><th>Inducer</th><td>IPTG</td></tr><tr><th>Inducer concentration</th><td>0.5</td></tr><tr><th>Inducer concentration unit</th><td>mM</td></tr><tr><th>Shaking (rpm)</th><td>180</td></tr><tr><th>Growth container (type and volume)</th><td>2.5 L baffled flask, 1 L culture</td></tr><tr><th>Expression / reaction time (h)</th><td>16</td></tr><tr><th>Lysis buffer</th><td>pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM</td></tr><tr><th>Recorded by</th><td>Josiah Carberry (ORCID test record)</td></tr></table>
</section>
<section><h2>4. Purification</h2>
<table class="kv"><tr><th>Workflow</th><td>Cell lysis → Centrifugation → Affinity → Size-exclusion (SEC)</td></tr></table>
<div class="step"><h3>Step 1 · Centrifugation</h3><p>Clarification by centrifugation at 30000 × g for 45 min at 4 °C in a Beckman Coulter Avanti J-15R.</p>
<table class="kv"><tr><th>Purpose</th><td>Clarification</td></tr><tr><th>Centrifuge</th><td>Beckman Coulter Avanti J-15R</td></tr><tr><th>RCF (× g)</th><td>30000</td></tr><tr><th>Duration (min)</th><td>45</td></tr><tr><th>Temperature (°C)</th><td>4</td></tr><tr><th>Plan step uid</th><td>4c09c933-6a76-4679-b532-517a8f60dd72</td></tr></table>
</div>
</section>
<section><h2>5. Pools and tubes</h2>
<p>No pools were recorded.</p>
</section>
<section><h2>6. Yield, quality and outcome</h2>
<table class="kv"><tr><th>Note</th><td>Mark the final output pool(s) to calculate yield.</td></tr></table>
</section>
<section><h2>7. Instrument files</h2>
<p>No instrument files were attached.</p>
</section>
<p class="gen">Written by PurifyLog 0.6.0 from the records of database a92abeec-d93e-43af-847c-480f6185f7b4. Values are as recorded in PurifyLog; nothing was re-measured or re-calculated for this report except the summary sentences.</p>','2633146aa6c7ef8bf9a42cf736fe2a84a7160858fa9c8b7a42061db3f4f02fc2',NULL,'556a97ed14301fffc81146faa0d898ed725e90541322f963713ca3d194e026c9',NULL,NULL,NULL,NULL,NULL,NULL);
CREATE TABLE expression_antibiotics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    antibiotic_id INTEGER REFERENCES antibiotics(id),
    antibiotic_name TEXT NOT NULL,
    concentration REAL,
    unit TEXT,
    UNIQUE(expression_batch_id, sequence_no)
);
INSERT INTO "expression_antibiotics" VALUES(1,1,1,1,'Kanamycin',50.0,'µg/mL');
INSERT INTO "expression_antibiotics" VALUES(2,2,1,1,'Kanamycin',50.0,'µg/mL');
CREATE TABLE expression_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_id TEXT NOT NULL UNIQUE,
    construct_id INTEGER NOT NULL REFERENCES constructs(id) ON DELETE CASCADE,
    source_type TEXT,
    source_plate_id INTEGER REFERENCES plates(id) ON DELETE SET NULL,
    host_strain_id INTEGER REFERENCES host_strains(id),
    host TEXT,
    medium_id INTEGER REFERENCES media(id),
    medium TEXT,
    culture_volume_l REAL,
    induction TEXT,
    temperature_c REAL,
    harvest_date TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
, "uid" TEXT);
INSERT INTO "expression_batches" VALUES(1,'DEMO001-E001',1,'Plate / colony',1,1,'BL21(DE3)',1,'LB',0.05,'IPTG 1 mM',37.0,'2026-09-14',NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','24a75513-4400-4cf7-ba9b-28eebdc14e12');
INSERT INTO "expression_batches" VALUES(2,'DEMO001-E002',1,'Plate / colony',1,1,'BL21(DE3)',3,'TB',2.0,'IPTG 0.5 mM',18.0,'2026-09-21',NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','303a6cbe-3108-49c5-8f05-de699a162b6e');
INSERT INTO "expression_batches" VALUES(3,'DEMO002-E001',2,'Other / direct',NULL,11,'Expi293F',11,'Expi293 Expression Medium',0.5,NULL,37.0,'2026-10-02',NULL,'2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','636c0f11-c936-456b-a8c7-25fa7d2ecdff');
INSERT INTO "expression_batches" VALUES(4,'DEMO003-E001',3,NULL,NULL,1,'BL21(DE3)',3,'TB',0.05,'IPTG 0.2 mM',18.0,'2026-09-30',NULL,'2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','e25ef159-2972-4b11-98a5-84de6158ba71');
CREATE TABLE expression_pellets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    tube_no INTEGER NOT NULL,
    mass_g REAL,
    physical_sample_id INTEGER NOT NULL REFERENCES physical_samples(id) ON DELETE CASCADE,
    UNIQUE(expression_batch_id, tube_no)
);
INSERT INTO "expression_pellets" VALUES(1,2,1,12.4,3);
INSERT INTO "expression_pellets" VALUES(2,2,2,11.9,4);
CREATE TABLE filtration_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    filtration_mode TEXT,
    filter_type TEXT,
    pore_size_um REAL,
    starting_volume_ml REAL,
    output TEXT
);
CREATE TABLE fplc_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_segment_id INTEGER NOT NULL REFERENCES fplc_run_segments(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    event_time TEXT,
    event_type TEXT,
    description TEXT,
    volume_ml REAL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(run_segment_id, sequence_no)
);
CREATE TABLE fplc_gradient_segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    phase_id INTEGER NOT NULL REFERENCES fplc_phases(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    segment_type TEXT,
    start_percent_b REAL,
    target_percent_b REAL,
    length_value REAL,
    length_unit TEXT,
    notes TEXT,
    UNIQUE(phase_id, sequence_no)
);
CREATE TABLE fplc_methods (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_id INTEGER NOT NULL REFERENCES operations(id) ON DELETE CASCADE,
    method_name TEXT,
    source_type TEXT NOT NULL DEFAULT 'manual',
    detail_level TEXT NOT NULL DEFAULT 'basic',
    imported_file_id INTEGER REFERENCES imported_files(id),
    notes TEXT,
    UNIQUE(operation_id)
);
INSERT INTO "fplc_methods" VALUES(1,3,NULL,'manual','basic',NULL,NULL);
INSERT INTO "fplc_methods" VALUES(2,4,NULL,'manual','basic',NULL,NULL);
CREATE TABLE fplc_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    system_name_snapshot TEXT,
    technique_id INTEGER REFERENCES separation_techniques(id),
    column_model_id INTEGER REFERENCES column_models(id),
    column_instance_id INTEGER REFERENCES column_instances(id),
    column_name_snapshot TEXT,
    column_manufacturer_snapshot TEXT,
    column_legacy_brand_snapshot TEXT,
    column_product_code_snapshot TEXT,
    column_volume_ml REAL,
    flow_rate_ml_min REAL,
    max_flow_rate_ml_min REAL,
    pressure_limit_mpa REAL,
    buffer_a TEXT,
    buffer_b TEXT,
    method_base_unit TEXT,
    uv1_nm REAL,
    fraction_type TEXT,
    fractions TEXT,
    output TEXT,
    execution_notes TEXT
);
INSERT INTO "fplc_operations" VALUES(3,2,NULL,'ÄKTA Pure',1,2,NULL,'HisTrap HP, 5 ml',NULL,NULL,NULL,NULL,5.0,NULL,NULL,'pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM','pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM',NULL,NULL,NULL,NULL,NULL,NULL);
INSERT INTO "fplc_operations" VALUES(4,2,NULL,'ÄKTA Pure',3,21,NULL,'HiLoad 16/600 Superdex 200 pg',NULL,NULL,NULL,NULL,1.0,NULL,NULL,'pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM',NULL,NULL,NULL,NULL,NULL,NULL,NULL);
CREATE TABLE fplc_phases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    method_id INTEGER NOT NULL REFERENCES fplc_methods(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    phase_type TEXT NOT NULL,
    name TEXT,
    source_type TEXT,
    inherit_flow INTEGER,
    flow_rate_ml_min REAL,
    volume_value REAL,
    volume_unit TEXT,
    buffer_a TEXT,
    buffer_b TEXT,
    percent_b REAL,
    elution_mode TEXT,
    fraction_mode TEXT,
    fraction_volume_ml REAL,
    notes TEXT,
    parameters_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(method_id, sequence_no)
);
CREATE TABLE fplc_run_segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    operation_id INTEGER NOT NULL REFERENCES operations(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    imported_file_id INTEGER REFERENCES imported_files(id),
    filename TEXT,
    segment_role TEXT,
    execution_status TEXT,
    result_name TEXT,
    result_state TEXT,
    system_name TEXT,
    instrument_configuration TEXT,
    column_name TEXT,
    technique TEXT,
    started_at TEXT,
    ended_at TEXT,
    pause_count INTEGER,
    notes TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    UNIQUE(operation_id, sequence_no)
);
CREATE TABLE host_strains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    organism TEXT,
    notes TEXT
, "genotype" TEXT, "ncbi_taxonomy_id" TEXT, "cellosaurus_id" TEXT);
INSERT INTO "host_strains" VALUES(1,'BL21(DE3)','Escherichia coli',NULL,NULL,'469008',NULL);
INSERT INTO "host_strains" VALUES(2,'Rosetta2(DE3)',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "host_strains" VALUES(3,'SHuffle T7',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "host_strains" VALUES(4,'HEK293',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "host_strains" VALUES(5,'Sf9',NULL,NULL,NULL,NULL,NULL);
INSERT INTO "host_strains" VALUES(11,'Expi293F',NULL,NULL,NULL,NULL,NULL);
CREATE TABLE imported_files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sha256 TEXT NOT NULL UNIQUE,
    original_filename TEXT NOT NULL,
    file_kind TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    imported_at TEXT NOT NULL,
    parser_version TEXT,
    parse_status TEXT,
    metadata_json TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE lookup_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    value TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL,
    UNIQUE(category, value)
);
INSERT INTO "lookup_values" VALUES(1,'Hosts','BL21(DE3)','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(2,'Hosts','Rosetta2(DE3)','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(3,'Hosts','SHuffle T7','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(4,'Hosts','HEK293','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(5,'Hosts','Sf9','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(6,'Antibiotics','Kanamycin','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(7,'Antibiotics','Ampicillin','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(8,'Antibiotics','Streptomycin','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(9,'Antibiotics','Chloramphenicol','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(10,'Media','LB','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(11,'Media','2xYT','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(12,'Media','TB','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(13,'Media','Auto-induction','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(14,'Media','LB agar','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(15,'Media','2xYT agar','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(16,'Storage units','-80°C freezer','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(17,'Storage units','-20°C freezer','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(18,'Storage units','4°C fridge','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(19,'Storage units','Cold room','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(20,'Storage units','Room-temperature cabinet','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(21,'Operation types','Cell lysis','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(22,'Operation types','Centrifugation','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(23,'Operation types','Filtration','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(24,'Operation types','FPLC chromatography','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(25,'Operation types','Buffer exchange / dialysis','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(26,'Operation types','QC / analytics','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(27,'Operation types','Storage','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(28,'Operation types','Other / free text','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(29,'Manufacturers','Cytiva','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(30,'Manufacturers','Beckman Coulter','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(31,'Manufacturers','Thermo Scientific','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(32,'Manufacturers','Eppendorf','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(33,'Manufacturers','DeNovix','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(34,'Manufacturers','Implen','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(35,'Manufacturers','Avestin','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(36,'Manufacturers','Sonics & Materials','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(37,'Manufacturers','Sartorius','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(38,'Manufacturers','Merck / MilliporeSigma','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(39,'Manufacturers','Bio-Rad','','2026-10-18T17:13:28Z');
INSERT INTO "lookup_values" VALUES(40,'Manufacturers','Knauer','','2026-10-18T17:13:28Z');
CREATE TABLE lysis_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    lysis_method TEXT,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    buffer_name TEXT,
    starting_volume_ml REAL,
    pressure_bar REAL,
    pressure_psi REAL,
    cycles INTEGER,
    duration_min REAL,
    temperature_c REAL,
    sonication_amplitude_percent REAL,
    pulse_on_s REAL,
    pulse_off_s REAL,
    additives TEXT,
    output TEXT
);
INSERT INTO "lysis_operations" VALUES(1,'Sonication',22,NULL,NULL,60.0,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Lysate');
CREATE TABLE maintenance_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_instance_id INTEGER REFERENCES equipment_instances(id) ON DELETE CASCADE,
    column_instance_id INTEGER REFERENCES column_instances(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    done_on TEXT NOT NULL,
    done_by TEXT,
    result TEXT,
    status_after TEXT,
    next_due TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    CHECK ((equipment_instance_id IS NULL) <> (column_instance_id IS NULL))
);
CREATE TABLE manufacturers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    legacy_name TEXT,
    website TEXT,
    notes TEXT
);
INSERT INTO "manufacturers" VALUES(1,'Cytiva','GE Healthcare Life Sciences',NULL,NULL);
INSERT INTO "manufacturers" VALUES(2,'Beckman Coulter',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(3,'Thermo Scientific',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(4,'Eppendorf',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(5,'DeNovix',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(6,'Implen',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(7,'Avestin',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(8,'Sonics & Materials',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(9,'Sartorius',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(10,'Merck / MilliporeSigma',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(11,'Bio-Rad',NULL,NULL,NULL);
INSERT INTO "manufacturers" VALUES(12,'Knauer',NULL,NULL,NULL);
CREATE TABLE media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    notes TEXT
);
INSERT INTO "media" VALUES(1,'LB',NULL);
INSERT INTO "media" VALUES(2,'2xYT',NULL);
INSERT INTO "media" VALUES(3,'TB',NULL);
INSERT INTO "media" VALUES(4,'Auto-induction',NULL);
INSERT INTO "media" VALUES(5,'LB agar',NULL);
INSERT INTO "media" VALUES(6,'2xYT agar',NULL);
INSERT INTO "media" VALUES(11,'Expi293 Expression Medium',NULL);
CREATE TABLE operations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purification_id INTEGER NOT NULL REFERENCES purifications(id) ON DELETE CASCADE,
    operation_no INTEGER NOT NULL,
    operation_type TEXT NOT NULL,
    custom_operation_name TEXT,
    notes TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL, "uid" TEXT,
    UNIQUE(purification_id, operation_no)
);
INSERT INTO "operations" VALUES(1,1,1,'Cell lysis',NULL,NULL,'{"purification_id":1,"operation_type":"Cell lysis","lysis_method":"Sonication","instrument":"Sonics & Materials Vibra-Cell","starting_volume_ml":60,"output":"Lysate"}','2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','1bf1e68c-f451-49d1-9848-32975bcfd62f');
INSERT INTO "operations" VALUES(2,1,2,'Centrifugation',NULL,NULL,'{"purification_id":1,"operation_type":"Centrifugation","centrifugation_purpose":"Clarification","centrifuge_name":"Beckman Coulter Avanti J-15R","rcf_xg":40000,"duration_min":45,"temperature_c":4}','2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','3b514c9e-4052-4afc-bd15-d242b6769c05');
INSERT INTO "operations" VALUES(3,1,3,'FPLC chromatography',NULL,NULL,'{"purification_id":1,"operation_type":"FPLC chromatography","fplc_technique":"Affinity","fplc_system":"ÄKTA Pure","column_name":"HisTrap HP, 5 ml","flow_rate_ml_min":5,"buffer_a":"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM","buffer_b":"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM"}','2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','c0eb4234-60a8-4582-b83b-1b27c90f0ed7');
INSERT INTO "operations" VALUES(4,1,4,'FPLC chromatography',NULL,NULL,'{"purification_id":1,"operation_type":"FPLC chromatography","fplc_technique":"Size-exclusion (SEC)","fplc_system":"ÄKTA Pure","column_name":"HiLoad 16/600 Superdex 200 pg","flow_rate_ml_min":1,"buffer_a":"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"}','2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','a4063e66-510e-4a5c-b9ec-9df1df2b7269');
INSERT INTO "operations" VALUES(5,2,1,'Centrifugation',NULL,NULL,'{"purification_id":2,"operation_type":"Centrifugation","centrifugation_purpose":"Clarification","centrifuge_name":"Beckman Coulter Avanti J-15R","rcf_xg":30000,"duration_min":45,"temperature_c":4,"plan_step_uid":"4c09c933-6a76-4679-b532-517a8f60dd72"}','2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','38c3441d-1f35-4abe-a723-ee37ffc173bf');
CREATE TABLE outcome_definitions (
          id INTEGER PRIMARY KEY, stage TEXT NOT NULL, outcome TEXT NOT NULL, readout TEXT,
          definition TEXT NOT NULL, sort_order INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
INSERT INTO "outcome_definitions" VALUES(1,'small_scale_screen','no_expression','SDS-PAGE of cleared lysate / affinity eluate','No band at the expected size. Example from EXPERT; replace with your lab''s threshold.',0,'2026-10-18T17:13:28Z');
INSERT INTO "outcome_definitions" VALUES(2,'small_scale_screen','low_yield','SDS-PAGE of affinity eluate','Weak band, or target not distinguishable from background contamination. Example from EXPERT; replace with your lab''s threshold.',1,'2026-10-18T17:13:28Z');
INSERT INTO "outcome_definitions" VALUES(3,'scale_up','low_yield','Final yield','Below the amount needed for the intended use (state mg/L). Example; replace with your lab''s threshold.',2,'2026-10-18T17:13:28Z');
INSERT INTO "outcome_definitions" VALUES(4,'purification','aggregated','Size-exclusion chromatography','Main peak in the void volume. Example from EXPERT; replace with your lab''s threshold.',3,'2026-10-18T17:13:28Z');
INSERT INTO "outcome_definitions" VALUES(5,'purification','degraded','SDS-PAGE or mass spectrometry','Lower-mass species or truncated mass. Example from EXPERT; replace with your lab''s threshold.',4,'2026-10-18T17:13:28Z');
INSERT INTO "outcome_definitions" VALUES(6,'quality_control','success','Purity and monodispersity','State the minimum purity (%) and SEC/DLS criterion your lab accepts.',5,'2026-10-18T17:13:28Z');
CREATE TABLE people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT,
    display_name TEXT NOT NULL,
    orcid TEXT UNIQUE,
    google_scholar_id TEXT UNIQUE,
    email TEXT,
    affiliation TEXT,
    ror_id TEXT,
    role TEXT,
    orcid_status TEXT,
    orcid_public_name TEXT,
    orcid_checked_at TEXT,
    share_in_exports INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (orcid IS NOT NULL OR google_scholar_id IS NOT NULL)
);
INSERT INTO "people" VALUES(1,'48a0b646-0a78-4b12-9027-0f67d0affa66','Josiah Carberry (ORCID test record)','0000-0002-1825-0097',NULL,NULL,'Brown University','05gq02987','Demo user','format_checked',NULL,NULL,1,1,'Fictitious researcher that ORCID uses for testing. Replace with your lab members (People page).','2026-10-18T17:13:28Z','2026-10-18T17:13:28Z');
CREATE TABLE physical_samples (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sample_code TEXT NOT NULL UNIQUE,
    sample_type TEXT NOT NULL,
    construct_id INTEGER REFERENCES constructs(id) ON DELETE CASCADE,
    plate_id INTEGER REFERENCES plates(id) ON DELETE CASCADE,
    expression_batch_id INTEGER REFERENCES expression_batches(id) ON DELETE CASCADE,
    pool_id INTEGER REFERENCES pools(id) ON DELETE CASCADE,
    label TEXT,
    amount_value REAL,
    amount_unit TEXT,
    notes TEXT,
    created_at TEXT NOT NULL
, "uid" TEXT);
INSERT INTO "physical_samples" VALUES(1,'DEMO001-STK01','Plasmid DNA',1,NULL,NULL,NULL,'pDEMO-KD miniprep',NULL,NULL,'120 ng/µL','2026-10-18T17:13:28Z','f04be5e3-40a3-4119-b4a6-19cf618be410');
INSERT INTO "physical_samples" VALUES(2,'DEMO001-PL01','Plate',1,1,NULL,NULL,'DEMO001-PL01',NULL,NULL,NULL,'2026-10-18T17:13:28Z','c105d74a-be9a-44c6-b1c0-c5e64c293600');
INSERT INTO "physical_samples" VALUES(3,'DEMO001-E002-PEL01','Expression pellet',1,NULL,2,NULL,'Pellet tube 1',12.4,'g',NULL,'2026-10-18T17:13:28Z','a09e01dc-e38b-4cc8-936a-85dbd3f358d8');
INSERT INTO "physical_samples" VALUES(4,'DEMO001-E002-PEL02','Expression pellet',1,NULL,2,NULL,'Pellet tube 2',11.9,'g',NULL,'2026-10-18T17:13:28Z','e9b1cce7-8cf4-4792-b139-ea702e518511');
INSERT INTO "physical_samples" VALUES(5,'DEMO001-E002-PUR01-P01','Purification pool',1,NULL,2,1,'IMAC eluate',15.0,'mL',NULL,'2026-10-18T17:13:28Z','c86a99f6-1082-4f03-be31-452542a2cfd1');
INSERT INTO "physical_samples" VALUES(6,'DEMO001-E002-PUR01-P02-A01','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 1',0.5,'mL',NULL,'2026-10-18T17:13:28Z','d191e485-6c51-46cc-923b-cd6cda088e1a');
INSERT INTO "physical_samples" VALUES(7,'DEMO001-E002-PUR01-P02-A02','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 2',0.5,'mL',NULL,'2026-10-18T17:13:28Z','a0b5a047-7bcb-481d-967c-9c57a65911fa');
INSERT INTO "physical_samples" VALUES(8,'DEMO001-E002-PUR01-P02-A03','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 3',0.5,'mL',NULL,'2026-10-18T17:13:28Z','5862f178-5f87-4837-aa57-e9d60bac6f7b');
INSERT INTO "physical_samples" VALUES(9,'DEMO001-E002-PUR01-P02-A04','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 4',0.5,'mL',NULL,'2026-10-18T17:13:28Z','91a3e17a-ec33-487d-8bd6-9f145747255b');
INSERT INTO "physical_samples" VALUES(10,'DEMO001-E002-PUR01-P02-A05','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 5',0.5,'mL',NULL,'2026-10-18T17:13:28Z','6a695141-31be-4861-b98a-b82aa5b20603');
INSERT INTO "physical_samples" VALUES(11,'DEMO001-E002-PUR01-P02-A06','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 6',0.5,'mL',NULL,'2026-10-18T17:13:28Z','89687aee-64a6-47da-9b1b-a6d5b80a04e0');
INSERT INTO "physical_samples" VALUES(12,'DEMO001-E002-PUR01-P02-A07','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 7',0.5,'mL',NULL,'2026-10-18T17:13:28Z','b5112f69-b25e-4fb0-98ef-19b922cdce6a');
CREATE TABLE plate_antibiotics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_id INTEGER NOT NULL REFERENCES plates(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    antibiotic_id INTEGER REFERENCES antibiotics(id),
    antibiotic_name TEXT NOT NULL,
    concentration REAL,
    unit TEXT,
    UNIQUE(plate_id, sequence_no)
);
INSERT INTO "plate_antibiotics" VALUES(1,1,1,1,'Kanamycin',50.0,'µg/mL');
CREATE TABLE plates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_id TEXT NOT NULL UNIQUE,
    construct_id INTEGER NOT NULL REFERENCES constructs(id) ON DELETE CASCADE,
    plate_type TEXT,
    host_strain_id INTEGER REFERENCES host_strains(id),
    host TEXT,
    medium_id INTEGER REFERENCES media(id),
    medium TEXT,
    prepared_date TEXT,
    colony_source TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
, "uid" TEXT);
INSERT INTO "plates" VALUES(1,'DEMO001-PL01',1,'Transformation / selection plate',1,'BL21(DE3)',5,'LB agar',NULL,NULL,NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','780e7896-f89b-4a69-bb42-b4a076d3d42f');
CREATE TABLE pool_aliquots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pool_id INTEGER NOT NULL REFERENCES pools(id) ON DELETE CASCADE,
    aliquot_no INTEGER NOT NULL,
    volume_ml REAL,
    concentration_mg_ml REAL,
    physical_sample_id INTEGER NOT NULL REFERENCES physical_samples(id) ON DELETE CASCADE,
    UNIQUE(pool_id, aliquot_no)
);
INSERT INTO "pool_aliquots" VALUES(1,1,1,15.0,2.5,5);
INSERT INTO "pool_aliquots" VALUES(2,2,1,0.5,6.0,6);
INSERT INTO "pool_aliquots" VALUES(3,2,2,0.5,6.0,7);
INSERT INTO "pool_aliquots" VALUES(4,2,3,0.5,6.0,8);
INSERT INTO "pool_aliquots" VALUES(5,2,4,0.5,6.0,9);
INSERT INTO "pool_aliquots" VALUES(6,2,5,0.5,6.0,10);
INSERT INTO "pool_aliquots" VALUES(7,2,6,0.5,6.0,11);
INSERT INTO "pool_aliquots" VALUES(8,2,7,0.5,6.0,12);
CREATE TABLE pools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pool_id TEXT NOT NULL UNIQUE,
    purification_id INTEGER NOT NULL REFERENCES purifications(id) ON DELETE CASCADE,
    parent_pool_id INTEGER REFERENCES pools(id) ON DELETE SET NULL,
    source_operation_id INTEGER REFERENCES operations(id) ON DELETE SET NULL,
    label TEXT,
    volume_ml REAL,
    concentration_mg_ml REAL,
    buffer TEXT,
    status TEXT,
    destination TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
, "uid" TEXT);
INSERT INTO "pools" VALUES(1,'DEMO001-E002-PUR01-P01',1,NULL,NULL,'IMAC eluate',15.0,2.5,NULL,'Used',NULL,NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','1b3a86dd-298f-4b56-b46b-b9b25ffc6476');
INSERT INTO "pools" VALUES(2,'DEMO001-E002-PUR01-P02',1,1,NULL,'SEC peak 2',3.5,6.0,'pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM','Stored',NULL,NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','c4a97c81-9292-441a-8033-2e38c78dfedb');
CREATE TABLE protocols (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','established','retired')),
    version INTEGER NOT NULL DEFAULT 1,
    purpose TEXT,
    reference TEXT,
    steps_json TEXT NOT NULL DEFAULT '[]',
    final_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    created_by_uid TEXT,
    created_by_name TEXT
);
INSERT INTO "protocols" VALUES(1,'a18cb6ae-1904-46d2-8620-1daaa5fee5c3','Demo: His6-TEV kinase domain (lysis, IMAC, SEC)','established',1,'His6-TEV kinase domains from E. coli, 1-4 L of culture. Synthetic demo record.','Demo SOP-001','[{"uid": "16ea8c68-0615-461f-aa90-3c87777f3df0", "type": "Cell lysis", "name": "Cell lysis", "defaults": {"lysis_method": "Sonication", "instrument": "Sonics & Materials Vibra-Cell", "starting_volume_ml": 60}, "record": [{"kind": "field", "key": "lysis_method", "label": "Lysis method"}, {"kind": "field", "key": "starting_volume_ml", "label": "Starting / suspension volume (mL)"}, {"kind": "field", "key": "buffer_a", "label": "Buffer (A)"}], "materials": [], "notes": ""}, {"uid": "270d8944-81d5-4558-891f-a2c90fa82d7d", "type": "Centrifugation", "name": "Centrifugation", "defaults": {"centrifugation_purpose": "Clarification", "centrifuge_name": "Beckman Coulter Avanti J-15R", "rcf_xg": 40000, "duration_min": 45, "temperature_c": 4}, "record": [{"kind": "field", "key": "rcf_xg", "label": "RCF (\u00d7 g)"}, {"kind": "field", "key": "duration_min", "label": "Duration (min)"}, {"kind": "field", "key": "temperature_c", "label": "Temperature (\u00b0C)"}], "materials": [], "notes": ""}, {"uid": "3dbd31e5-427a-4085-82b4-f864ce9f8365", "type": "FPLC chromatography", "name": "Affinity", "defaults": {"fplc_technique": "Affinity", "fplc_system": "\u00c4KTA Pure", "column_name": "HisTrap HP, 5 ml", "flow_rate_ml_min": 5.0, "buffer_a": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM", "buffer_b": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM"}, "record": [{"kind": "field", "key": "column_name", "label": "Column"}, {"kind": "field", "key": "buffer_a", "label": "Buffer (A)"}, {"kind": "field", "key": "fractions", "label": "Fractions pooled"}, {"kind": "file", "key": "run_file", "label": "Run file from the instrument (chromatogram)"}, {"kind": "expert", "key": "output_target_mass_mg", "label": "Protein after this step (mg, EXPERT)"}, {"kind": "expert", "key": "measurement_method", "label": "How the amount was measured (EXPERT)"}, {"kind": "custom", "key": "", "label": "SDS-PAGE of IMAC fractions (gel image reference)"}], "materials": ["Imidazole 2 M stock, 50 mL"], "notes": ""}, {"uid": "bb08a089-8232-45a0-83de-285cddd58716", "type": "FPLC chromatography", "name": "Size-exclusion (SEC)", "defaults": {"fplc_technique": "Size-exclusion (SEC)", "fplc_system": "\u00c4KTA Pure", "column_name": "HiLoad 16/600 Superdex 200 pg", "flow_rate_ml_min": 0.8, "buffer_a": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"}, "record": [{"kind": "field", "key": "column_name", "label": "Column"}, {"kind": "field", "key": "buffer_a", "label": "Buffer (A)"}, {"kind": "field", "key": "fractions", "label": "Fractions pooled"}, {"kind": "file", "key": "run_file", "label": "Run file from the instrument (chromatogram)"}, {"kind": "expert", "key": "output_target_mass_mg", "label": "Protein after this step (mg, EXPERT)"}, {"kind": "expert", "key": "measurement_method", "label": "How the amount was measured (EXPERT)"}], "materials": [], "notes": ""}]','["final_pool", "final_volume", "final_concentration", "final_buffer", "final_purity"]','2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','48a0b646-0a78-4b12-9027-0f67d0affa66','Josiah Carberry (ORCID test record)');
CREATE TABLE purification_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid TEXT NOT NULL UNIQUE,
    purification_id INTEGER NOT NULL UNIQUE REFERENCES purifications(id) ON DELETE CASCADE,
    mode TEXT NOT NULL CHECK (mode IN ('protocol','exploratory')),
    protocol_uid TEXT,
    protocol_name TEXT,
    protocol_version INTEGER,
    protocol_status TEXT,
    steps_json TEXT NOT NULL DEFAULT '[]',
    final_json TEXT NOT NULL DEFAULT '[]',
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    created_by_uid TEXT,
    created_by_name TEXT
);
INSERT INTO "purification_plans" VALUES(1,'97a6b539-629a-427c-8da1-18240cd3acf6',2,'protocol','a18cb6ae-1904-46d2-8620-1daaa5fee5c3','Demo: His6-TEV kinase domain (lysis, IMAC, SEC)',1,'established','[{"uid": "13806a35-e902-4f46-89df-89d20fd79939", "type": "Cell lysis", "name": "Cell lysis", "defaults": {"lysis_method": "Sonication", "instrument": "Sonics & Materials Vibra-Cell", "starting_volume_ml": 60}, "record": [{"kind": "field", "key": "lysis_method", "label": "Lysis method"}, {"kind": "field", "key": "starting_volume_ml", "label": "Starting / suspension volume (mL)"}, {"kind": "field", "key": "buffer_a", "label": "Buffer (A)"}], "materials": [], "notes": ""}, {"uid": "4c09c933-6a76-4679-b532-517a8f60dd72", "type": "Centrifugation", "name": "Centrifugation", "defaults": {"centrifugation_purpose": "Clarification", "centrifuge_name": "Beckman Coulter Avanti J-15R", "rcf_xg": 40000, "duration_min": 45, "temperature_c": 4}, "record": [{"kind": "field", "key": "rcf_xg", "label": "RCF (\u00d7 g)"}, {"kind": "field", "key": "duration_min", "label": "Duration (min)"}, {"kind": "field", "key": "temperature_c", "label": "Temperature (\u00b0C)"}], "materials": [], "notes": "", "deviation_note": "Other rotor"}, {"uid": "161a68bd-c584-4a8c-a829-e8deddbbdc1b", "type": "FPLC chromatography", "name": "Affinity", "defaults": {"fplc_technique": "Affinity", "fplc_system": "\u00c4KTA Pure", "column_name": "HisTrap HP, 5 ml", "flow_rate_ml_min": 5.0, "buffer_a": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM", "buffer_b": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM"}, "record": [{"kind": "field", "key": "column_name", "label": "Column"}, {"kind": "field", "key": "buffer_a", "label": "Buffer (A)"}, {"kind": "field", "key": "fractions", "label": "Fractions pooled"}, {"kind": "file", "key": "run_file", "label": "Run file from the instrument (chromatogram)"}, {"kind": "expert", "key": "output_target_mass_mg", "label": "Protein after this step (mg, EXPERT)"}, {"kind": "expert", "key": "measurement_method", "label": "How the amount was measured (EXPERT)"}, {"kind": "custom", "key": "", "label": "SDS-PAGE of IMAC fractions (gel image reference)"}], "materials": ["Imidazole 2 M stock, 50 mL"], "notes": ""}, {"uid": "4495aa4c-a0ad-4f4a-850f-f0e1378d3ebc", "type": "FPLC chromatography", "name": "Size-exclusion (SEC)", "defaults": {"fplc_technique": "Size-exclusion (SEC)", "fplc_system": "\u00c4KTA Pure", "column_name": "HiLoad 16/600 Superdex 200 pg", "flow_rate_ml_min": 1.0, "buffer_a": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"}, "record": [{"kind": "field", "key": "column_name", "label": "Column"}, {"kind": "field", "key": "buffer_a", "label": "Buffer (A)"}, {"kind": "field", "key": "fractions", "label": "Fractions pooled"}, {"kind": "file", "key": "run_file", "label": "Run file from the instrument (chromatogram)"}, {"kind": "expert", "key": "output_target_mass_mg", "label": "Protein after this step (mg, EXPERT)"}, {"kind": "expert", "key": "measurement_method", "label": "How the amount was measured (EXPERT)"}], "materials": [], "notes": ""}]','["final_pool", "final_volume", "final_concentration", "final_buffer", "final_purity"]','','2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','48a0b646-0a78-4b12-9027-0f67d0affa66','Josiah Carberry (ORCID test record)');
CREATE TABLE purifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purification_id TEXT NOT NULL UNIQUE,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    source_pool_id INTEGER REFERENCES pools(id) ON DELETE SET NULL,
    purification_date TEXT,
    starting_material TEXT,
    workflow_summary TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
, "uid" TEXT);
INSERT INTO "purifications" VALUES(1,'DEMO001-E002-PUR01',2,NULL,'2026-09-22','Pellet tube 1 (12.4 g)','Lysis → IMAC → TEV → SEC',NULL,'2026-10-18T17:13:28Z','2026-10-18T17:13:28Z','5cd3c206-3d4f-4a70-beac-57091d14ded6');
INSERT INTO "purifications" VALUES(2,'DEMO001-E002-PUR02',2,NULL,'2026-10-15',NULL,'Cell lysis → Centrifugation → Affinity → Size-exclusion (SEC)',NULL,'2026-10-18T17:13:29Z','2026-10-18T17:13:29Z','4a51546a-6c9c-40eb-811a-85ffa0893714');
CREATE TABLE qc_operations (
    operation_id INTEGER PRIMARY KEY REFERENCES operations(id) ON DELETE CASCADE,
    analytics_method TEXT,
    equipment_model_id INTEGER REFERENCES equipment_models(id),
    equipment_instance_id INTEGER REFERENCES equipment_instances(id),
    sample_fraction TEXT,
    wavelength_nm REAL,
    a280_absorbance REAL,
    dilution_factor REAL,
    pathlength_mm REAL,
    extinction_coefficient REAL,
    molecular_weight_kda REAL,
    concentration_mg_ml REAL,
    result TEXT
);
CREATE TABLE reporting_metadata (
          entity_type TEXT NOT NULL, record_id INTEGER NOT NULL, revision INTEGER NOT NULL,
          fields_json TEXT NOT NULL, updated_at TEXT NOT NULL,
          PRIMARY KEY(entity_type,record_id));
INSERT INTO "reporting_metadata" VALUES('constructs',1,1,'{"gene_name": "DEMO1", "ncbi_taxonomy_id": "9606", "localisation": "intracellular", "sequence_scope": "full_expressed", "coding_dna_sequence": "ATGGGCAGCAGCCATCATCATCATCATCATAGCAGCGGCGAAAACCTGTATTTTCAGGGCAGCCGTGAACTGGTGCTGATGACCGTGCGTTATGATTATAAAAAACTGCATAGCCTGCTGACCCCGAGCAGCATTCCGAGCCTGATTTGCGCGAAAGCGCGTGAAAGCCGTATTGCGAGCTATTTTATTTTTGAAGATGGCCAGGGCGTGGGCAGCGGCCCGCTGAAAGCGCCGGAACGTCTGCTGGAAGAAATTAACTGGAAATTTCCGCTGGAAGCGACCCCGGGCGGCATTCATCGTGGCTATCTGCTGCTGACCCGTCATCTGAGCCCGACCAAATGGATTGGCGTGCTGCAGACCCATCTGGTGATTCTGCTGAGCGCGCTGGATAGCCGTAGCGCGGTGTTTCTGTATTTTCGTCCGAAACATATTAACATTTATTGCACCTATCGTAAATTTATTTTTATTCCGGTGGTGCTGCAGCTGGGCATGGAACTGAGCATGCTGTTTATTAGCTATGGCCATGATGAAACCCAGGCGGCGAACATGTATAAAGTGATTAGCCTGGTGATTGGCGTGGATCAGTTTATTATTCTGAGCACCCTGAGCCATCTGATGTATGCGACCGAAGAAATTGTGAGCCGTATTTTTCCGAGCGTGCTGCAGATTGTGGTGGATGTGCATACCCCGATTGTGGCGATGCAGTATCTGGGCCGTGATCCGACCGGCAACATTGTGGCGCGTGCGATTCTGCTGGTGACCCGTAAAAGCGATCAGCGTAAAGCGCCGCTGGTGCAGATGAGCAAAGGCAACGCGGAAATGCTGCTGAGCGTGGTGACCATTTTTCCGGTGAACCTGGATATTCTGCGTTAA", "sequence_verified": "yes", "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('expressions',1,1,'{"expression_system": "bacterial", "scale": "small_scale_screen", "outcome": "insoluble", "failure_reason": "Strong band in the pellet, none in the cleared lysate.", "total_expression": "none", "expression_assay": "SDS-PAGE of total vs cleared lysate, Coomassie", "pre_induction_temperature_c": 37.0, "induction_od600": 0.6, "inducer": "IPTG", "inducer_concentration": 1.0, "inducer_unit": "mM", "agitation_rpm": 220.0, "vessel_type": "24-well block, 3 mL", "post_induction_h": 4.0, "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('expressions',2,1,'{"expression_system": "bacterial", "scale": "scale_up", "outcome": "success", "total_expression": "high", "expression_assay": "SDS-PAGE of cleared lysate", "medium_composition": "Terrific Broth, 0.4% glycerol", "pre_induction_temperature_c": 37.0, "induction_od600": 0.8, "inducer": "IPTG", "inducer_concentration": 0.5, "inducer_unit": "mM", "agitation_rpm": 180.0, "vessel_type": "2.5 L baffled flask, 1 L culture", "post_induction_h": 16.0, "lysis_buffer": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM", "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('operations',3,1,'{"buffer_composition": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM", "output_target_mass_mg": 38.0, "measurement_method": "A280, ε = 28880 M⁻¹ cm⁻¹"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('operations',4,1,'{"output_target_mass_mg": 21.0, "measurement_method": "A280, ε = 28880 M⁻¹ cm⁻¹"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('pools',1,1,'{"sample_role": "intermediate"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('pools',2,1,'{"sample_role": "final", "purity_percent": 95.0, "purity_method": "SDS-PAGE densitometry", "purity_assessed_after_step": "SEC", "aggregation_status": "monodisperse", "tm_c": 52.5, "stability_method": "nanoDSF", "ms_identity_confirmed": "yes", "identity_method": "Intact mass MS", "identity_result": "confirmed", "concentration_method": "A280, ε = 28880 M⁻¹ cm⁻¹", "storage_temperature_c": -80.0, "buffer_composition": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('purifications',1,1,'{"outcome": "success", "purified": "yes", "purification_outcome_method": "SDS-PAGE, Coomassie", "right_size": "yes", "yield_method": "A280 of pooled IMAC eluate", "step2_yield_method": "A280 of SEC peak", "tag_removal": "TEV protease, overnight at 4 °C, reverse IMAC", "final_buffer_composition": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM", "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-18T17:13:28Z');
INSERT INTO "reporting_metadata" VALUES('constructs',2,1,'{"localisation": "secreted", "confidential": "yes", "sequence_scope": "unknown"}','2026-10-18T17:13:29Z');
INSERT INTO "reporting_metadata" VALUES('expressions',3,1,'{"expression_system": "mammalian", "scale": "scale_up", "transfection_method": "ExpiFectamine, 1 µg DNA per mL", "cell_density_per_ml": 3000000.0, "agitation_rpm": 125.0, "vessel_type": "2 L shake flask", "post_induction_h": 120.0, "outcome": "not_assessed"}','2026-10-18T17:13:29Z');
INSERT INTO "reporting_metadata" VALUES('constructs',3,1,'{"sequence_scope": "full_expressed", "ncbi_taxonomy_id": "9606"}','2026-10-18T17:13:29Z');
INSERT INTO "reporting_metadata" VALUES('expressions',4,1,'{"expression_system": "bacterial", "scale": "small_scale_screen", "outcome": "success", "total_expression": "medium", "expression_assay": "SDS-PAGE of cleared lysate", "inducer": "IPTG", "inducer_concentration": 0.2, "inducer_unit": "mM", "pre_induction_temperature_c": 37.0, "post_induction_h": 16.0, "vessel_type": "24-well block, 3 mL"}','2026-10-18T17:13:29Z');
CREATE TABLE retired_ids (
    uid TEXT PRIMARY KEY,
    table_name TEXT NOT NULL,
    record_id INTEGER,
    local_code TEXT,
    retired_at TEXT NOT NULL
);
CREATE TABLE rotor_models (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id),
    name TEXT NOT NULL,
    rotor_type TEXT,
    max_rpm REAL,
    max_rcf_xg REAL,
    capacity TEXT,
    notes TEXT,
    UNIQUE(manufacturer_id, name)
);
INSERT INTO "rotor_models" VALUES(1,2,'JS-4.750','Swinging bucket',NULL,NULL,'4 × 750 mL family','Reference rotor used in the prototype; verify exact installed configuration.');
CREATE TABLE sample_location_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    physical_sample_id INTEGER NOT NULL REFERENCES physical_samples(id) ON DELETE CASCADE,
    storage_location_id INTEGER NOT NULL REFERENCES storage_locations(id),
    moved_in_at TEXT NOT NULL,
    moved_out_at TEXT,
    notes TEXT
);
INSERT INTO "sample_location_history" VALUES(1,1,5,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(2,2,7,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(3,3,10,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(4,4,11,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(5,6,13,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(6,7,14,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(7,8,15,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(8,9,16,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(9,10,17,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(10,11,18,'2026-10-18T17:13:28Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(11,12,19,'2026-10-18T17:13:28Z',NULL,'Initial location');
CREATE TABLE schema_version (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);
INSERT INTO "schema_version" VALUES('0.6.0','2026-10-18T17:13:28Z');
CREATE TABLE separation_techniques (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);
INSERT INTO "separation_techniques" VALUES(1,'Affinity');
INSERT INTO "separation_techniques" VALUES(2,'Ion exchange');
INSERT INTO "separation_techniques" VALUES(3,'Size-exclusion (SEC)');
INSERT INTO "separation_techniques" VALUES(4,'Desalting');
INSERT INTO "separation_techniques" VALUES(5,'Hydrophobic interaction (HIC)');
INSERT INTO "separation_techniques" VALUES(6,'Mixed-mode / multimodal');
INSERT INTO "separation_techniques" VALUES(7,'Other');
CREATE TABLE session_actor (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    person_id INTEGER
);
INSERT INTO "session_actor" VALUES(1,NULL);
CREATE TABLE starter_cultures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    expression_batch_id INTEGER NOT NULL REFERENCES expression_batches(id) ON DELETE CASCADE,
    sequence_no INTEGER NOT NULL,
    source_type TEXT,
    source_plate_id INTEGER REFERENCES plates(id) ON DELETE SET NULL,
    host_strain_id INTEGER REFERENCES host_strains(id),
    host TEXT,
    medium_id INTEGER REFERENCES media(id),
    medium TEXT,
    volume_ml REAL,
    inoculum_used_ml REAL,
    temperature_c REAL,
    growth_time_h REAL,
    notes TEXT,
    UNIQUE(expression_batch_id, sequence_no)
);
INSERT INTO "starter_cultures" VALUES(1,2,1,'Plate / colony',1,1,'BL21(DE3)',1,'LB',50.0,20.0,37.0,16.0,NULL);
CREATE TABLE storage_locations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parent_id INTEGER REFERENCES storage_locations(id),
    location_type TEXT NOT NULL,
    name TEXT NOT NULL,
    temperature_c REAL,
    notes TEXT,
    UNIQUE(parent_id, location_type, name)
);
INSERT INTO "storage_locations" VALUES(1,NULL,'Site / lab','Lab 1',NULL,NULL);
INSERT INTO "storage_locations" VALUES(2,1,'Storage unit','-20°C freezer',NULL,NULL);
INSERT INTO "storage_locations" VALUES(3,2,'Shelf / rack','Rack 2',NULL,NULL);
INSERT INTO "storage_locations" VALUES(4,3,'Box','Plasmids A',NULL,NULL);
INSERT INTO "storage_locations" VALUES(5,4,'Position','C4',NULL,NULL);
INSERT INTO "storage_locations" VALUES(6,NULL,'Storage unit','4°C fridge',NULL,NULL);
INSERT INTO "storage_locations" VALUES(7,6,'Shelf / rack','Shelf 1',NULL,NULL);
INSERT INTO "storage_locations" VALUES(8,1,'Storage unit','-80°C freezer',NULL,NULL);
INSERT INTO "storage_locations" VALUES(9,8,'Box','Pellets 2026',NULL,NULL);
INSERT INTO "storage_locations" VALUES(10,9,'Position','A1',NULL,NULL);
INSERT INTO "storage_locations" VALUES(11,9,'Position','A2',NULL,NULL);
INSERT INTO "storage_locations" VALUES(12,8,'Box','Proteins',NULL,NULL);
INSERT INTO "storage_locations" VALUES(13,12,'Position','B1',NULL,NULL);
INSERT INTO "storage_locations" VALUES(14,12,'Position','B2',NULL,NULL);
INSERT INTO "storage_locations" VALUES(15,12,'Position','B3',NULL,NULL);
INSERT INTO "storage_locations" VALUES(16,12,'Position','B4',NULL,NULL);
INSERT INTO "storage_locations" VALUES(17,12,'Position','B5',NULL,NULL);
INSERT INTO "storage_locations" VALUES(18,12,'Position','B6',NULL,NULL);
INSERT INTO "storage_locations" VALUES(19,12,'Position','B7',NULL,NULL);
INSERT INTO "storage_locations" VALUES(20,1,'Storage unit','Bench area',NULL,NULL);
INSERT INTO "storage_locations" VALUES(21,1,'Storage unit','Cold room',NULL,NULL);
CREATE INDEX maintenance_by_equipment ON maintenance_events(equipment_instance_id, done_on);
CREATE INDEX maintenance_by_column ON maintenance_events(column_instance_id, done_on);
CREATE INDEX experiment_reports_by_purification ON experiment_reports(purification_id, version);
CREATE TRIGGER experiment_reports_frozen
BEFORE UPDATE OF uid, purification_uid, purification_code, version, created_at, author_uid, author_name, author_orcid,
    authenticated, reason, app_version, report_format, data_json, data_sha256, body_html, body_sha256, previous_sha256,
    record_sha256 ON experiment_reports
BEGIN SELECT RAISE(ABORT, 'Experiment reports are frozen: write a new version instead'); END;
CREATE TRIGGER experiment_reports_reviewed_once
BEFORE UPDATE OF reviewed_by_uid, reviewed_by_name, reviewed_by_orcid, reviewed_at, review_note, review_sha256 ON experiment_reports
WHEN OLD.review_sha256 IS NOT NULL
BEGIN SELECT RAISE(ABORT, 'This report has already been reviewed'); END;
CREATE TRIGGER experiment_reports_kept
BEFORE DELETE ON experiment_reports
BEGIN SELECT RAISE(ABORT, 'Experiment reports cannot be deleted'); END;
CREATE INDEX idx_expr_construct ON expression_batches(construct_id);
CREATE INDEX idx_plate_construct ON plates(construct_id);
CREATE INDEX idx_pur_expr ON purifications(expression_batch_id);
CREATE INDEX idx_ops_pur ON operations(purification_id, operation_no);
CREATE INDEX idx_pool_pur ON pools(purification_id);
CREATE INDEX idx_location_parent ON storage_locations(parent_id);
CREATE INDEX idx_sample_construct ON physical_samples(construct_id);
CREATE INDEX idx_sample_expr ON physical_samples(expression_batch_id);
CREATE INDEX idx_sample_pool ON physical_samples(pool_id);
CREATE UNIQUE INDEX "ux_constructs_uid" ON "constructs"(uid);
CREATE TRIGGER "uid_lock_constructs" BEFORE UPDATE OF uid ON "constructs"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_constructs" AFTER INSERT ON "constructs"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "constructs" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_constructs" AFTER DELETE ON "constructs"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'constructs', OLD.id, OLD."internal_id", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_plates_uid" ON "plates"(uid);
CREATE TRIGGER "uid_lock_plates" BEFORE UPDATE OF uid ON "plates"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_plates" AFTER INSERT ON "plates"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "plates" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_plates" AFTER DELETE ON "plates"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'plates', OLD.id, OLD."plate_id", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_expression_batches_uid" ON "expression_batches"(uid);
CREATE TRIGGER "uid_lock_expression_batches" BEFORE UPDATE OF uid ON "expression_batches"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_expression_batches" AFTER INSERT ON "expression_batches"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "expression_batches" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_expression_batches" AFTER DELETE ON "expression_batches"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'expression_batches', OLD.id, OLD."expression_id", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_purifications_uid" ON "purifications"(uid);
CREATE TRIGGER "uid_lock_purifications" BEFORE UPDATE OF uid ON "purifications"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_purifications" AFTER INSERT ON "purifications"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "purifications" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_purifications" AFTER DELETE ON "purifications"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'purifications', OLD.id, OLD."purification_id", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_operations_uid" ON "operations"(uid);
CREATE TRIGGER "uid_lock_operations" BEFORE UPDATE OF uid ON "operations"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_operations" AFTER INSERT ON "operations"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "operations" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_operations" AFTER DELETE ON "operations"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'operations', OLD.id, 'OP' || OLD.operation_no, strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_pools_uid" ON "pools"(uid);
CREATE TRIGGER "uid_lock_pools" BEFORE UPDATE OF uid ON "pools"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_pools" AFTER INSERT ON "pools"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "pools" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_pools" AFTER DELETE ON "pools"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'pools', OLD.id, OLD."pool_id", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_physical_samples_uid" ON "physical_samples"(uid);
CREATE TRIGGER "uid_lock_physical_samples" BEFORE UPDATE OF uid ON "physical_samples"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_physical_samples" AFTER INSERT ON "physical_samples"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "physical_samples" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_physical_samples" AFTER DELETE ON "physical_samples"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'physical_samples', OLD.id, OLD."sample_code", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_equipment_instances_uid" ON "equipment_instances"(uid);
CREATE TRIGGER "uid_lock_equipment_instances" BEFORE UPDATE OF uid ON "equipment_instances"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_equipment_instances" AFTER INSERT ON "equipment_instances"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "equipment_instances" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_equipment_instances" AFTER DELETE ON "equipment_instances"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'equipment_instances', OLD.id, OLD."asset_tag", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_column_instances_uid" ON "column_instances"(uid);
CREATE TRIGGER "uid_lock_column_instances" BEFORE UPDATE OF uid ON "column_instances"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_column_instances" AFTER INSERT ON "column_instances"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "column_instances" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_column_instances" AFTER DELETE ON "column_instances"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'column_instances', OLD.id, OLD."asset_tag", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE UNIQUE INDEX "ux_people_uid" ON "people"(uid);
CREATE TRIGGER "uid_lock_people" BEFORE UPDATE OF uid ON "people"
            WHEN OLD.uid IS NOT NULL AND NEW.uid IS NOT OLD.uid
            BEGIN SELECT RAISE(ABORT, 'Persistent IDs cannot be changed'); END;
CREATE TRIGGER "uid_assign_people" AFTER INSERT ON "people"
            WHEN NEW.uid IS NULL
            BEGIN UPDATE "people" SET uid=(SELECT lower(substr(h,1,8)||'-'||substr(h,9,4)||'-4'||substr(h,14,3)||'-'||substr('89ab',1+(abs(random())%4),1)||substr(h,18,3)||'-'||substr(h,21,12)) FROM (SELECT hex(randomblob(16)) AS h)) WHERE rowid=NEW.rowid; END;
CREATE TRIGGER "uid_retire_people" AFTER DELETE ON "people"
            WHEN OLD.uid IS NOT NULL
            BEGIN INSERT OR IGNORE INTO retired_ids(uid, table_name, record_id, local_code, retired_at)
                  VALUES(OLD.uid, 'people', OLD.id, OLD."orcid", strftime('%Y-%m-%dT%H:%M:%SZ','now')); END;
CREATE INDEX audit_by_record ON audit_events(table_name,record_id,id);
CREATE TRIGGER "audit_constructs_insert" AFTER INSERT ON "constructs" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'constructs',NEW."id",'insert',NULL,json_object('id',NEW."id",'internal_id',NEW."internal_id",'target_name',NEW."target_name",'description',NEW."description",'domain_boundaries',NEW."domain_boundaries",'source_organism',NEW."source_organism",'plasmid_name',NEW."plasmid_name",'vector_backbone',NEW."vector_backbone",'cloning_sites',NEW."cloning_sites",'antibiotic_resistance',NEW."antibiotic_resistance",'tag_fusion',NEW."tag_fusion",'n_terminal_sequence',NEW."n_terminal_sequence",'c_terminal_sequence',NEW."c_terminal_sequence",'sequence',NEW."sequence",'sequence_length',NEW."sequence_length",'molecular_weight_kda',NEW."molecular_weight_kda",'extinction_coefficient',NEW."extinction_coefficient",'theoretical_pi',NEW."theoretical_pi",'cleavage_protease',NEW."cleavage_protease",'cleavage_site',NEW."cleavage_site",'processing_notes',NEW."processing_notes",'client',NEW."client",'project',NEW."project",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_constructs_update" AFTER UPDATE ON "constructs" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'constructs',NEW."id",'update',json_object('id',OLD."id",'internal_id',OLD."internal_id",'target_name',OLD."target_name",'description',OLD."description",'domain_boundaries',OLD."domain_boundaries",'source_organism',OLD."source_organism",'plasmid_name',OLD."plasmid_name",'vector_backbone',OLD."vector_backbone",'cloning_sites',OLD."cloning_sites",'antibiotic_resistance',OLD."antibiotic_resistance",'tag_fusion',OLD."tag_fusion",'n_terminal_sequence',OLD."n_terminal_sequence",'c_terminal_sequence',OLD."c_terminal_sequence",'sequence',OLD."sequence",'sequence_length',OLD."sequence_length",'molecular_weight_kda',OLD."molecular_weight_kda",'extinction_coefficient',OLD."extinction_coefficient",'theoretical_pi',OLD."theoretical_pi",'cleavage_protease',OLD."cleavage_protease",'cleavage_site',OLD."cleavage_site",'processing_notes',OLD."processing_notes",'client',OLD."client",'project',OLD."project",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),json_object('id',NEW."id",'internal_id',NEW."internal_id",'target_name',NEW."target_name",'description',NEW."description",'domain_boundaries',NEW."domain_boundaries",'source_organism',NEW."source_organism",'plasmid_name',NEW."plasmid_name",'vector_backbone',NEW."vector_backbone",'cloning_sites',NEW."cloning_sites",'antibiotic_resistance',NEW."antibiotic_resistance",'tag_fusion',NEW."tag_fusion",'n_terminal_sequence',NEW."n_terminal_sequence",'c_terminal_sequence',NEW."c_terminal_sequence",'sequence',NEW."sequence",'sequence_length',NEW."sequence_length",'molecular_weight_kda',NEW."molecular_weight_kda",'extinction_coefficient',NEW."extinction_coefficient",'theoretical_pi',NEW."theoretical_pi",'cleavage_protease',NEW."cleavage_protease",'cleavage_site',NEW."cleavage_site",'processing_notes',NEW."processing_notes",'client',NEW."client",'project',NEW."project",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_constructs_delete" AFTER DELETE ON "constructs" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'constructs',OLD."id",'delete',json_object('id',OLD."id",'internal_id',OLD."internal_id",'target_name',OLD."target_name",'description',OLD."description",'domain_boundaries',OLD."domain_boundaries",'source_organism',OLD."source_organism",'plasmid_name',OLD."plasmid_name",'vector_backbone',OLD."vector_backbone",'cloning_sites',OLD."cloning_sites",'antibiotic_resistance',OLD."antibiotic_resistance",'tag_fusion',OLD."tag_fusion",'n_terminal_sequence',OLD."n_terminal_sequence",'c_terminal_sequence',OLD."c_terminal_sequence",'sequence',OLD."sequence",'sequence_length',OLD."sequence_length",'molecular_weight_kda',OLD."molecular_weight_kda",'extinction_coefficient',OLD."extinction_coefficient",'theoretical_pi',OLD."theoretical_pi",'cleavage_protease',OLD."cleavage_protease",'cleavage_site',OLD."cleavage_site",'processing_notes',OLD."processing_notes",'client',OLD."client",'project',OLD."project",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_expression_batches_insert" AFTER INSERT ON "expression_batches" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'expression_batches',NEW."id",'insert',NULL,json_object('id',NEW."id",'expression_id',NEW."expression_id",'construct_id',NEW."construct_id",'source_type',NEW."source_type",'source_plate_id',NEW."source_plate_id",'host_strain_id',NEW."host_strain_id",'host',NEW."host",'medium_id',NEW."medium_id",'medium',NEW."medium",'culture_volume_l',NEW."culture_volume_l",'induction',NEW."induction",'temperature_c',NEW."temperature_c",'harvest_date',NEW."harvest_date",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_expression_batches_update" AFTER UPDATE ON "expression_batches" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'expression_batches',NEW."id",'update',json_object('id',OLD."id",'expression_id',OLD."expression_id",'construct_id',OLD."construct_id",'source_type',OLD."source_type",'source_plate_id',OLD."source_plate_id",'host_strain_id',OLD."host_strain_id",'host',OLD."host",'medium_id',OLD."medium_id",'medium',OLD."medium",'culture_volume_l',OLD."culture_volume_l",'induction',OLD."induction",'temperature_c',OLD."temperature_c",'harvest_date',OLD."harvest_date",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),json_object('id',NEW."id",'expression_id',NEW."expression_id",'construct_id',NEW."construct_id",'source_type',NEW."source_type",'source_plate_id',NEW."source_plate_id",'host_strain_id',NEW."host_strain_id",'host',NEW."host",'medium_id',NEW."medium_id",'medium',NEW."medium",'culture_volume_l',NEW."culture_volume_l",'induction',NEW."induction",'temperature_c',NEW."temperature_c",'harvest_date',NEW."harvest_date",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_expression_batches_delete" AFTER DELETE ON "expression_batches" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'expression_batches',OLD."id",'delete',json_object('id',OLD."id",'expression_id',OLD."expression_id",'construct_id',OLD."construct_id",'source_type',OLD."source_type",'source_plate_id',OLD."source_plate_id",'host_strain_id',OLD."host_strain_id",'host',OLD."host",'medium_id',OLD."medium_id",'medium',OLD."medium",'culture_volume_l',OLD."culture_volume_l",'induction',OLD."induction",'temperature_c',OLD."temperature_c",'harvest_date',OLD."harvest_date",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_purifications_insert" AFTER INSERT ON "purifications" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'purifications',NEW."id",'insert',NULL,json_object('id',NEW."id",'purification_id',NEW."purification_id",'expression_batch_id',NEW."expression_batch_id",'source_pool_id',NEW."source_pool_id",'purification_date',NEW."purification_date",'starting_material',NEW."starting_material",'workflow_summary',NEW."workflow_summary",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_purifications_update" AFTER UPDATE ON "purifications" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'purifications',NEW."id",'update',json_object('id',OLD."id",'purification_id',OLD."purification_id",'expression_batch_id',OLD."expression_batch_id",'source_pool_id',OLD."source_pool_id",'purification_date',OLD."purification_date",'starting_material',OLD."starting_material",'workflow_summary',OLD."workflow_summary",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),json_object('id',NEW."id",'purification_id',NEW."purification_id",'expression_batch_id',NEW."expression_batch_id",'source_pool_id',NEW."source_pool_id",'purification_date',NEW."purification_date",'starting_material',NEW."starting_material",'workflow_summary',NEW."workflow_summary",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_purifications_delete" AFTER DELETE ON "purifications" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'purifications',OLD."id",'delete',json_object('id',OLD."id",'purification_id',OLD."purification_id",'expression_batch_id',OLD."expression_batch_id",'source_pool_id',OLD."source_pool_id",'purification_date',OLD."purification_date",'starting_material',OLD."starting_material",'workflow_summary',OLD."workflow_summary",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_operations_insert" AFTER INSERT ON "operations" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'operations',NEW."id",'insert',NULL,json_object('id',NEW."id",'purification_id',NEW."purification_id",'operation_no',NEW."operation_no",'operation_type',NEW."operation_type",'custom_operation_name',NEW."custom_operation_name",'notes',NEW."notes",'details_json',NEW."details_json",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_operations_update" AFTER UPDATE ON "operations" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'operations',NEW."id",'update',json_object('id',OLD."id",'purification_id',OLD."purification_id",'operation_no',OLD."operation_no",'operation_type',OLD."operation_type",'custom_operation_name',OLD."custom_operation_name",'notes',OLD."notes",'details_json',OLD."details_json",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),json_object('id',NEW."id",'purification_id',NEW."purification_id",'operation_no',NEW."operation_no",'operation_type',NEW."operation_type",'custom_operation_name',NEW."custom_operation_name",'notes',NEW."notes",'details_json',NEW."details_json",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_operations_delete" AFTER DELETE ON "operations" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'operations',OLD."id",'delete',json_object('id',OLD."id",'purification_id',OLD."purification_id",'operation_no',OLD."operation_no",'operation_type',OLD."operation_type",'custom_operation_name',OLD."custom_operation_name",'notes',OLD."notes",'details_json',OLD."details_json",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_pools_insert" AFTER INSERT ON "pools" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'pools',NEW."id",'insert',NULL,json_object('id',NEW."id",'pool_id',NEW."pool_id",'purification_id',NEW."purification_id",'parent_pool_id',NEW."parent_pool_id",'source_operation_id',NEW."source_operation_id",'label',NEW."label",'volume_ml',NEW."volume_ml",'concentration_mg_ml',NEW."concentration_mg_ml",'buffer',NEW."buffer",'status',NEW."status",'destination',NEW."destination",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_pools_update" AFTER UPDATE ON "pools" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'pools',NEW."id",'update',json_object('id',OLD."id",'pool_id',OLD."pool_id",'purification_id',OLD."purification_id",'parent_pool_id',OLD."parent_pool_id",'source_operation_id',OLD."source_operation_id",'label',OLD."label",'volume_ml',OLD."volume_ml",'concentration_mg_ml',OLD."concentration_mg_ml",'buffer',OLD."buffer",'status',OLD."status",'destination',OLD."destination",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),json_object('id',NEW."id",'pool_id',NEW."pool_id",'purification_id',NEW."purification_id",'parent_pool_id',NEW."parent_pool_id",'source_operation_id',NEW."source_operation_id",'label',NEW."label",'volume_ml',NEW."volume_ml",'concentration_mg_ml',NEW."concentration_mg_ml",'buffer',NEW."buffer",'status',NEW."status",'destination',NEW."destination",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_pools_delete" AFTER DELETE ON "pools" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'pools',OLD."id",'delete',json_object('id',OLD."id",'pool_id',OLD."pool_id",'purification_id',OLD."purification_id",'parent_pool_id',OLD."parent_pool_id",'source_operation_id',OLD."source_operation_id",'label',OLD."label",'volume_ml',OLD."volume_ml",'concentration_mg_ml',OLD."concentration_mg_ml",'buffer',OLD."buffer",'status',OLD."status",'destination',OLD."destination",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_plates_insert" AFTER INSERT ON "plates" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'plates',NEW."id",'insert',NULL,json_object('id',NEW."id",'plate_id',NEW."plate_id",'construct_id',NEW."construct_id",'plate_type',NEW."plate_type",'host_strain_id',NEW."host_strain_id",'host',NEW."host",'medium_id',NEW."medium_id",'medium',NEW."medium",'prepared_date',NEW."prepared_date",'colony_source',NEW."colony_source",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_plates_update" AFTER UPDATE ON "plates" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'plates',NEW."id",'update',json_object('id',OLD."id",'plate_id',OLD."plate_id",'construct_id',OLD."construct_id",'plate_type',OLD."plate_type",'host_strain_id',OLD."host_strain_id",'host',OLD."host",'medium_id',OLD."medium_id",'medium',OLD."medium",'prepared_date',OLD."prepared_date",'colony_source',OLD."colony_source",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),json_object('id',NEW."id",'plate_id',NEW."plate_id",'construct_id',NEW."construct_id",'plate_type',NEW."plate_type",'host_strain_id',NEW."host_strain_id",'host',NEW."host",'medium_id',NEW."medium_id",'medium',NEW."medium",'prepared_date',NEW."prepared_date",'colony_source',NEW."colony_source",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_plates_delete" AFTER DELETE ON "plates" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'plates',OLD."id",'delete',json_object('id',OLD."id",'plate_id',OLD."plate_id",'construct_id',OLD."construct_id",'plate_type',OLD."plate_type",'host_strain_id',OLD."host_strain_id",'host',OLD."host",'medium_id',OLD."medium_id",'medium',OLD."medium",'prepared_date',OLD."prepared_date",'colony_source',OLD."colony_source",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_physical_samples_insert" AFTER INSERT ON "physical_samples" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'physical_samples',NEW."id",'insert',NULL,json_object('id',NEW."id",'sample_code',NEW."sample_code",'sample_type',NEW."sample_type",'construct_id',NEW."construct_id",'plate_id',NEW."plate_id",'expression_batch_id',NEW."expression_batch_id",'pool_id',NEW."pool_id",'label',NEW."label",'amount_value',NEW."amount_value",'amount_unit',NEW."amount_unit",'notes',NEW."notes",'created_at',NEW."created_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_physical_samples_update" AFTER UPDATE ON "physical_samples" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'physical_samples',NEW."id",'update',json_object('id',OLD."id",'sample_code',OLD."sample_code",'sample_type',OLD."sample_type",'construct_id',OLD."construct_id",'plate_id',OLD."plate_id",'expression_batch_id',OLD."expression_batch_id",'pool_id',OLD."pool_id",'label',OLD."label",'amount_value',OLD."amount_value",'amount_unit',OLD."amount_unit",'notes',OLD."notes",'created_at',OLD."created_at",'uid',OLD."uid"),json_object('id',NEW."id",'sample_code',NEW."sample_code",'sample_type',NEW."sample_type",'construct_id',NEW."construct_id",'plate_id',NEW."plate_id",'expression_batch_id',NEW."expression_batch_id",'pool_id',NEW."pool_id",'label',NEW."label",'amount_value',NEW."amount_value",'amount_unit',NEW."amount_unit",'notes',NEW."notes",'created_at',NEW."created_at",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_physical_samples_delete" AFTER DELETE ON "physical_samples" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'physical_samples',OLD."id",'delete',json_object('id',OLD."id",'sample_code',OLD."sample_code",'sample_type',OLD."sample_type",'construct_id',OLD."construct_id",'plate_id',OLD."plate_id",'expression_batch_id',OLD."expression_batch_id",'pool_id',OLD."pool_id",'label',OLD."label",'amount_value',OLD."amount_value",'amount_unit',OLD."amount_unit",'notes',OLD."notes",'created_at',OLD."created_at",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_reporting_metadata_insert" AFTER INSERT ON "reporting_metadata" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'reporting_metadata:' || NEW.entity_type,NEW."record_id",'insert',NULL,json_object('entity_type',NEW."entity_type",'record_id',NEW."record_id",'revision',NEW."revision",'fields_json',NEW."fields_json",'updated_at',NEW."updated_at"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_reporting_metadata_update" AFTER UPDATE ON "reporting_metadata" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'reporting_metadata:' || NEW.entity_type,NEW."record_id",'update',json_object('entity_type',OLD."entity_type",'record_id',OLD."record_id",'revision',OLD."revision",'fields_json',OLD."fields_json",'updated_at',OLD."updated_at"),json_object('entity_type',NEW."entity_type",'record_id',NEW."record_id",'revision',NEW."revision",'fields_json',NEW."fields_json",'updated_at',NEW."updated_at"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_reporting_metadata_delete" AFTER DELETE ON "reporting_metadata" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'reporting_metadata:' || OLD.entity_type,OLD."record_id",'delete',json_object('entity_type',OLD."entity_type",'record_id',OLD."record_id",'revision',OLD."revision",'fields_json',OLD."fields_json",'updated_at',OLD."updated_at"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_people_insert" AFTER INSERT ON "people" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'people',NEW."id",'insert',NULL,json_object('id',NEW."id",'uid',NEW."uid",'display_name',NEW."display_name",'orcid',NEW."orcid",'google_scholar_id',NEW."google_scholar_id",'email',NEW."email",'affiliation',NEW."affiliation",'ror_id',NEW."ror_id",'role',NEW."role",'orcid_status',NEW."orcid_status",'orcid_public_name',NEW."orcid_public_name",'orcid_checked_at',NEW."orcid_checked_at",'share_in_exports',NEW."share_in_exports",'active',NEW."active",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_people_update" AFTER UPDATE ON "people" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'people',NEW."id",'update',json_object('id',OLD."id",'uid',OLD."uid",'display_name',OLD."display_name",'orcid',OLD."orcid",'google_scholar_id',OLD."google_scholar_id",'email',OLD."email",'affiliation',OLD."affiliation",'ror_id',OLD."ror_id",'role',OLD."role",'orcid_status',OLD."orcid_status",'orcid_public_name',OLD."orcid_public_name",'orcid_checked_at',OLD."orcid_checked_at",'share_in_exports',OLD."share_in_exports",'active',OLD."active",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at"),json_object('id',NEW."id",'uid',NEW."uid",'display_name',NEW."display_name",'orcid',NEW."orcid",'google_scholar_id',NEW."google_scholar_id",'email',NEW."email",'affiliation',NEW."affiliation",'ror_id',NEW."ror_id",'role',NEW."role",'orcid_status',NEW."orcid_status",'orcid_public_name',NEW."orcid_public_name",'orcid_checked_at',NEW."orcid_checked_at",'share_in_exports',NEW."share_in_exports",'active',NEW."active",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_people_delete" AFTER DELETE ON "people" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'people',OLD."id",'delete',json_object('id',OLD."id",'uid',OLD."uid",'display_name',OLD."display_name",'orcid',OLD."orcid",'google_scholar_id',OLD."google_scholar_id",'email',OLD."email",'affiliation',OLD."affiliation",'ror_id',OLD."ror_id",'role',OLD."role",'orcid_status',OLD."orcid_status",'orcid_public_name',OLD."orcid_public_name",'orcid_checked_at',OLD."orcid_checked_at",'share_in_exports',OLD."share_in_exports",'active',OLD."active",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_equipment_instances_insert" AFTER INSERT ON "equipment_instances" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'equipment_instances',NEW."id",'insert',NULL,json_object('id',NEW."id",'equipment_model_id',NEW."equipment_model_id",'asset_tag',NEW."asset_tag",'display_name',NEW."display_name",'serial_number',NEW."serial_number",'storage_location_id',NEW."storage_location_id",'status',NEW."status",'notes',NEW."notes",'last_service_date',NEW."last_service_date",'next_service_due',NEW."next_service_due",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_equipment_instances_update" AFTER UPDATE ON "equipment_instances" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'equipment_instances',NEW."id",'update',json_object('id',OLD."id",'equipment_model_id',OLD."equipment_model_id",'asset_tag',OLD."asset_tag",'display_name',OLD."display_name",'serial_number',OLD."serial_number",'storage_location_id',OLD."storage_location_id",'status',OLD."status",'notes',OLD."notes",'last_service_date',OLD."last_service_date",'next_service_due',OLD."next_service_due",'uid',OLD."uid"),json_object('id',NEW."id",'equipment_model_id',NEW."equipment_model_id",'asset_tag',NEW."asset_tag",'display_name',NEW."display_name",'serial_number',NEW."serial_number",'storage_location_id',NEW."storage_location_id",'status',NEW."status",'notes',NEW."notes",'last_service_date',NEW."last_service_date",'next_service_due',NEW."next_service_due",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_equipment_instances_delete" AFTER DELETE ON "equipment_instances" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'equipment_instances',OLD."id",'delete',json_object('id',OLD."id",'equipment_model_id',OLD."equipment_model_id",'asset_tag',OLD."asset_tag",'display_name',OLD."display_name",'serial_number',OLD."serial_number",'storage_location_id',OLD."storage_location_id",'status',OLD."status",'notes',OLD."notes",'last_service_date',OLD."last_service_date",'next_service_due',OLD."next_service_due",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_column_instances_insert" AFTER INSERT ON "column_instances" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'column_instances',NEW."id",'insert',NULL,json_object('id',NEW."id",'column_model_id',NEW."column_model_id",'asset_tag',NEW."asset_tag",'serial_number',NEW."serial_number",'first_used_date',NEW."first_used_date",'run_count',NEW."run_count",'storage_location_id',NEW."storage_location_id",'status',NEW."status",'notes',NEW."notes",'last_cleaned_date',NEW."last_cleaned_date",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_column_instances_update" AFTER UPDATE ON "column_instances" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'column_instances',NEW."id",'update',json_object('id',OLD."id",'column_model_id',OLD."column_model_id",'asset_tag',OLD."asset_tag",'serial_number',OLD."serial_number",'first_used_date',OLD."first_used_date",'run_count',OLD."run_count",'storage_location_id',OLD."storage_location_id",'status',OLD."status",'notes',OLD."notes",'last_cleaned_date',OLD."last_cleaned_date",'uid',OLD."uid"),json_object('id',NEW."id",'column_model_id',NEW."column_model_id",'asset_tag',NEW."asset_tag",'serial_number',NEW."serial_number",'first_used_date',NEW."first_used_date",'run_count',NEW."run_count",'storage_location_id',NEW."storage_location_id",'status',NEW."status",'notes',NEW."notes",'last_cleaned_date',NEW."last_cleaned_date",'uid',NEW."uid"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_column_instances_delete" AFTER DELETE ON "column_instances" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'column_instances',OLD."id",'delete',json_object('id',OLD."id",'column_model_id',OLD."column_model_id",'asset_tag',OLD."asset_tag",'serial_number',OLD."serial_number",'first_used_date',OLD."first_used_date",'run_count',OLD."run_count",'storage_location_id',OLD."storage_location_id",'status',OLD."status",'notes',OLD."notes",'last_cleaned_date',OLD."last_cleaned_date",'uid',OLD."uid"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_maintenance_events_insert" AFTER INSERT ON "maintenance_events" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'maintenance_events',NEW."id",'insert',NULL,json_object('id',NEW."id",'equipment_instance_id',NEW."equipment_instance_id",'column_instance_id',NEW."column_instance_id",'kind',NEW."kind",'done_on',NEW."done_on",'done_by',NEW."done_by",'result',NEW."result",'status_after',NEW."status_after",'next_due',NEW."next_due",'notes',NEW."notes",'created_at',NEW."created_at"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_maintenance_events_update" AFTER UPDATE ON "maintenance_events" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'maintenance_events',NEW."id",'update',json_object('id',OLD."id",'equipment_instance_id',OLD."equipment_instance_id",'column_instance_id',OLD."column_instance_id",'kind',OLD."kind",'done_on',OLD."done_on",'done_by',OLD."done_by",'result',OLD."result",'status_after',OLD."status_after",'next_due',OLD."next_due",'notes',OLD."notes",'created_at',OLD."created_at"),json_object('id',NEW."id",'equipment_instance_id',NEW."equipment_instance_id",'column_instance_id',NEW."column_instance_id",'kind',NEW."kind",'done_on',NEW."done_on",'done_by',NEW."done_by",'result',NEW."result",'status_after',NEW."status_after",'next_due',NEW."next_due",'notes',NEW."notes",'created_at',NEW."created_at"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_maintenance_events_delete" AFTER DELETE ON "maintenance_events" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'maintenance_events',OLD."id",'delete',json_object('id',OLD."id",'equipment_instance_id',OLD."equipment_instance_id",'column_instance_id',OLD."column_instance_id",'kind',OLD."kind",'done_on',OLD."done_on",'done_by',OLD."done_by",'result',OLD."result",'status_after',OLD."status_after",'next_due',OLD."next_due",'notes',OLD."notes",'created_at',OLD."created_at"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_protocols_insert" AFTER INSERT ON "protocols" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'protocols',NEW."id",'insert',NULL,json_object('id',NEW."id",'uid',NEW."uid",'name',NEW."name",'status',NEW."status",'version',NEW."version",'purpose',NEW."purpose",'reference',NEW."reference",'steps_json',NEW."steps_json",'final_json',NEW."final_json",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'created_by_uid',NEW."created_by_uid",'created_by_name',NEW."created_by_name"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_protocols_update" AFTER UPDATE ON "protocols" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'protocols',NEW."id",'update',json_object('id',OLD."id",'uid',OLD."uid",'name',OLD."name",'status',OLD."status",'version',OLD."version",'purpose',OLD."purpose",'reference',OLD."reference",'steps_json',OLD."steps_json",'final_json',OLD."final_json",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'created_by_uid',OLD."created_by_uid",'created_by_name',OLD."created_by_name"),json_object('id',NEW."id",'uid',NEW."uid",'name',NEW."name",'status',NEW."status",'version',NEW."version",'purpose',NEW."purpose",'reference',NEW."reference",'steps_json',NEW."steps_json",'final_json',NEW."final_json",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'created_by_uid',NEW."created_by_uid",'created_by_name',NEW."created_by_name"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_protocols_delete" AFTER DELETE ON "protocols" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'protocols',OLD."id",'delete',json_object('id',OLD."id",'uid',OLD."uid",'name',OLD."name",'status',OLD."status",'version',OLD."version",'purpose',OLD."purpose",'reference',OLD."reference",'steps_json',OLD."steps_json",'final_json',OLD."final_json",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'created_by_uid',OLD."created_by_uid",'created_by_name',OLD."created_by_name"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_purification_plans_insert" AFTER INSERT ON "purification_plans" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'purification_plans',NEW."id",'insert',NULL,json_object('id',NEW."id",'uid',NEW."uid",'purification_id',NEW."purification_id",'mode',NEW."mode",'protocol_uid',NEW."protocol_uid",'protocol_name',NEW."protocol_name",'protocol_version',NEW."protocol_version",'protocol_status',NEW."protocol_status",'steps_json',NEW."steps_json",'final_json',NEW."final_json",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'created_by_uid',NEW."created_by_uid",'created_by_name',NEW."created_by_name"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_purification_plans_update" AFTER UPDATE ON "purification_plans" WHEN OLD.uid IS NOT NULL BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'purification_plans',NEW."id",'update',json_object('id',OLD."id",'uid',OLD."uid",'purification_id',OLD."purification_id",'mode',OLD."mode",'protocol_uid',OLD."protocol_uid",'protocol_name',OLD."protocol_name",'protocol_version',OLD."protocol_version",'protocol_status',OLD."protocol_status",'steps_json',OLD."steps_json",'final_json',OLD."final_json",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'created_by_uid',OLD."created_by_uid",'created_by_name',OLD."created_by_name"),json_object('id',NEW."id",'uid',NEW."uid",'purification_id',NEW."purification_id",'mode',NEW."mode",'protocol_uid',NEW."protocol_uid",'protocol_name',NEW."protocol_name",'protocol_version',NEW."protocol_version",'protocol_status',NEW."protocol_status",'steps_json',NEW."steps_json",'final_json',NEW."final_json",'notes',NEW."notes",'created_at',NEW."created_at",'updated_at',NEW."updated_at",'created_by_uid',NEW."created_by_uid",'created_by_name',NEW."created_by_name"),(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER "audit_purification_plans_delete" AFTER DELETE ON "purification_plans" BEGIN INSERT INTO audit_events(event_at,table_name,record_id,action,old_json,new_json,actor_person_id) VALUES(strftime('%Y-%m-%dT%H:%M:%fZ','now'),'purification_plans',OLD."id",'delete',json_object('id',OLD."id",'uid',OLD."uid",'purification_id',OLD."purification_id",'mode',OLD."mode",'protocol_uid',OLD."protocol_uid",'protocol_name',OLD."protocol_name",'protocol_version',OLD."protocol_version",'protocol_status',OLD."protocol_status",'steps_json',OLD."steps_json",'final_json',OLD."final_json",'notes',OLD."notes",'created_at',OLD."created_at",'updated_at',OLD."updated_at",'created_by_uid',OLD."created_by_uid",'created_by_name',OLD."created_by_name"),NULL,(SELECT person_id FROM session_actor WHERE id=1)); END;
CREATE TRIGGER cleanup_reporting_constructs
              AFTER DELETE ON "constructs" BEGIN
              DELETE FROM reporting_metadata WHERE entity_type='constructs' AND record_id=OLD.id; END;
CREATE TRIGGER cleanup_reporting_expressions
              AFTER DELETE ON "expression_batches" BEGIN
              DELETE FROM reporting_metadata WHERE entity_type='expressions' AND record_id=OLD.id; END;
CREATE TRIGGER cleanup_reporting_purifications
              AFTER DELETE ON "purifications" BEGIN
              DELETE FROM reporting_metadata WHERE entity_type='purifications' AND record_id=OLD.id; END;
CREATE TRIGGER cleanup_reporting_operations
              AFTER DELETE ON "operations" BEGIN
              DELETE FROM reporting_metadata WHERE entity_type='operations' AND record_id=OLD.id; END;
CREATE TRIGGER cleanup_reporting_pools
              AFTER DELETE ON "pools" BEGIN
              DELETE FROM reporting_metadata WHERE entity_type='pools' AND record_id=OLD.id; END;
DELETE FROM "sqlite_sequence";
INSERT INTO "sqlite_sequence" VALUES('manufacturers',36);
INSERT INTO "sqlite_sequence" VALUES('equipment_categories',29);
INSERT INTO "sqlite_sequence" VALUES('separation_techniques',32);
INSERT INTO "sqlite_sequence" VALUES('media',12);
INSERT INTO "sqlite_sequence" VALUES('antibiotics',7);
INSERT INTO "sqlite_sequence" VALUES('host_strains',12);
INSERT INTO "sqlite_sequence" VALUES('chemicals',24);
INSERT INTO "sqlite_sequence" VALUES('lookup_values',40);
INSERT INTO "sqlite_sequence" VALUES('equipment_models',22);
INSERT INTO "sqlite_sequence" VALUES('rotor_models',1);
INSERT INTO "sqlite_sequence" VALUES('column_models',25);
INSERT INTO "sqlite_sequence" VALUES('people',1);
INSERT INTO "sqlite_sequence" VALUES('constructs',3);
INSERT INTO "sqlite_sequence" VALUES('physical_samples',12);
INSERT INTO "sqlite_sequence" VALUES('storage_locations',21);
INSERT INTO "sqlite_sequence" VALUES('sample_location_history',11);
INSERT INTO "sqlite_sequence" VALUES('plates',1);
INSERT INTO "sqlite_sequence" VALUES('plate_antibiotics',1);
INSERT INTO "sqlite_sequence" VALUES('expression_batches',4);
INSERT INTO "sqlite_sequence" VALUES('expression_antibiotics',2);
INSERT INTO "sqlite_sequence" VALUES('starter_cultures',1);
INSERT INTO "sqlite_sequence" VALUES('expression_pellets',2);
INSERT INTO "sqlite_sequence" VALUES('purifications',2);
INSERT INTO "sqlite_sequence" VALUES('operations',5);
INSERT INTO "sqlite_sequence" VALUES('fplc_methods',2);
INSERT INTO "sqlite_sequence" VALUES('pools',2);
INSERT INTO "sqlite_sequence" VALUES('pool_aliquots',8);
INSERT INTO "sqlite_sequence" VALUES('equipment_instances',3);
INSERT INTO "sqlite_sequence" VALUES('column_instances',1);
INSERT INTO "sqlite_sequence" VALUES('protocols',1);
INSERT INTO "sqlite_sequence" VALUES('purification_plans',1);
INSERT INTO "sqlite_sequence" VALUES('experiment_reports',1);
COMMIT;