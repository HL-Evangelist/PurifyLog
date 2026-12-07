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
INSERT INTO "app_settings" VALUES('database_uid','896dd496-927e-4453-b822-ccdb7b324ed1');
INSERT INTO "app_settings" VALUES('anonymisation_salt','ce0760f2-4ad6-4a98-bca7-67cfb75b79e0');
INSERT INTO "app_settings" VALUES('lab_name','Fixture lab');
INSERT INTO "app_settings" VALUES('institution_ror','052gg0110');
CREATE TABLE audit_events (
          id INTEGER PRIMARY KEY, event_at TEXT NOT NULL, table_name TEXT NOT NULL,
          record_id INTEGER NOT NULL, action TEXT NOT NULL,
          old_json TEXT, new_json TEXT, actor_person_id INTEGER);
INSERT INTO "audit_events" VALUES(1,'2026-10-12T11:09:51.026Z','people',1,'insert',NULL,'{"id":1,"uid":"9ba684c2-0415-49e6-84e7-4d05f27f9288","display_name":"Josiah Carberry (ORCID test record)","orcid":"0000-0002-1825-0097","google_scholar_id":null,"email":null,"affiliation":"Brown University","ror_id":"05gq02987","role":"Demo user","orcid_status":"format_checked","orcid_public_name":null,"orcid_checked_at":null,"share_in_exports":1,"active":1,"notes":"Fictitious researcher that ORCID uses for testing. Replace with your lab members (People page).","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z"}',NULL);
INSERT INTO "audit_events" VALUES(2,'2026-10-12T11:09:51.039Z','constructs',1,'insert',NULL,'{"id":1,"internal_id":"DEMO001","target_name":"Demo kinase domain","description":"Synthetic demo record (invented sequence)","domain_boundaries":"K12-E280","source_organism":"Homo sapiens","plasmid_name":"pDEMO-KD","vector_backbone":"pET28b","cloning_sites":null,"antibiotic_resistance":"Kanamycin","tag_fusion":"His6-TEV","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"MGSSHHHHHHSSGENLYFQGSRELVLMTVRYDYKKLHSLLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQRKAPLVQMSKGNAEMLLSVVTIFPVNLDILR","sequence_length":290,"molecular_weight_kda":32.737,"extinction_coefficient":28880.0,"theoretical_pi":9.26,"cleavage_protease":"TEV","cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"80db9667-8277-4b48-9e7c-9a7010de82c4"}',1);
INSERT INTO "audit_events" VALUES(3,'2026-10-12T11:09:51.040Z','physical_samples',1,'insert',NULL,'{"id":1,"sample_code":"DEMO001-STK01","sample_type":"Plasmid DNA","construct_id":1,"plate_id":null,"expression_batch_id":null,"pool_id":null,"label":"pDEMO-KD miniprep","amount_value":null,"amount_unit":null,"notes":"120 ng/µL","created_at":"2026-10-12T11:09:51Z","uid":"ed352727-27dc-47bd-9ae4-070c055f65da"}',1);
INSERT INTO "audit_events" VALUES(4,'2026-10-12T11:09:51.051Z','reporting_metadata:constructs',1,'insert',NULL,'{"entity_type":"constructs","record_id":1,"revision":1,"fields_json":"{\"gene_name\": \"DEMO1\", \"ncbi_taxonomy_id\": \"9606\", \"localisation\": \"intracellular\", \"sequence_scope\": \"full_expressed\", \"coding_dna_sequence\": \"ATGGGCAGCAGCCATCATCATCATCATCATAGCAGCGGCGAAAACCTGTATTTTCAGGGCAGCCGTGAACTGGTGCTGATGACCGTGCGTTATGATTATAAAAAACTGCATAGCCTGCTGACCCCGAGCAGCATTCCGAGCCTGATTTGCGCGAAAGCGCGTGAAAGCCGTATTGCGAGCTATTTTATTTTTGAAGATGGCCAGGGCGTGGGCAGCGGCCCGCTGAAAGCGCCGGAACGTCTGCTGGAAGAAATTAACTGGAAATTTCCGCTGGAAGCGACCCCGGGCGGCATTCATCGTGGCTATCTGCTGCTGACCCGTCATCTGAGCCCGACCAAATGGATTGGCGTGCTGCAGACCCATCTGGTGATTCTGCTGAGCGCGCTGGATAGCCGTAGCGCGGTGTTTCTGTATTTTCGTCCGAAACATATTAACATTTATTGCACCTATCGTAAATTTATTTTTATTCCGGTGGTGCTGCAGCTGGGCATGGAACTGAGCATGCTGTTTATTAGCTATGGCCATGATGAAACCCAGGCGGCGAACATGTATAAAGTGATTAGCCTGGTGATTGGCGTGGATCAGTTTATTATTCTGAGCACCCTGAGCCATCTGATGTATGCGACCGAAGAAATTGTGAGCCGTATTTTTCCGAGCGTGCTGCAGATTGTGGTGGATGTGCATACCCCGATTGTGGCGATGCAGTATCTGGGCCGTGATCCGACCGGCAACATTGTGGCGCGTGCGATTCTGCTGGTGACCCGTAAAAGCGATCAGCGTAAAGCGCCGCTGGTGCAGATGAGCAAAGGCAACGCGGAAATGCTGCTGAGCGTGGTGACCATTTTTCCGGTGAACCTGGATATTCTGCGTTAA\", \"sequence_verified\": \"yes\", \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(5,'2026-10-12T11:09:51.058Z','plates',1,'insert',NULL,'{"id":1,"plate_id":"DEMO001-PL01","construct_id":1,"plate_type":"Transformation / selection plate","host_strain_id":1,"host":"BL21(DE3)","medium_id":5,"medium":"LB agar","prepared_date":null,"colony_source":null,"notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"ecc41265-9913-4613-91ff-25dd6393f6f4"}',1);
INSERT INTO "audit_events" VALUES(6,'2026-10-12T11:09:51.058Z','physical_samples',2,'insert',NULL,'{"id":2,"sample_code":"DEMO001-PL01","sample_type":"Plate","construct_id":1,"plate_id":1,"expression_batch_id":null,"pool_id":null,"label":"DEMO001-PL01","amount_value":null,"amount_unit":null,"notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"41a33686-077a-4a36-aec4-63cd9a0f7d3c"}',1);
INSERT INTO "audit_events" VALUES(7,'2026-10-12T11:09:51.066Z','expression_batches',1,'insert',NULL,'{"id":1,"expression_id":"DEMO001-E001","construct_id":1,"source_type":"Plate / colony","source_plate_id":1,"host_strain_id":1,"host":"BL21(DE3)","medium_id":1,"medium":"LB","culture_volume_l":0.05,"induction":"IPTG 1 mM","temperature_c":37.0,"harvest_date":"2026-09-14","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"88c39856-352d-40a6-8bdb-6a135bccc7df"}',1);
INSERT INTO "audit_events" VALUES(8,'2026-10-12T11:09:51.075Z','reporting_metadata:expressions',1,'insert',NULL,'{"entity_type":"expressions","record_id":1,"revision":1,"fields_json":"{\"expression_system\": \"bacterial\", \"scale\": \"small_scale_screen\", \"outcome\": \"insoluble\", \"failure_reason\": \"Strong band in the pellet, none in the cleared lysate.\", \"total_expression\": \"none\", \"expression_assay\": \"SDS-PAGE of total vs cleared lysate, Coomassie\", \"pre_induction_temperature_c\": 37.0, \"induction_od600\": 0.6, \"inducer\": \"IPTG\", \"inducer_concentration\": 1.0, \"inducer_unit\": \"mM\", \"agitation_rpm\": 220.0, \"vessel_type\": \"24-well block, 3 mL\", \"post_induction_h\": 4.0, \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(9,'2026-10-12T11:09:51.081Z','expression_batches',2,'insert',NULL,'{"id":2,"expression_id":"DEMO001-E002","construct_id":1,"source_type":"Plate / colony","source_plate_id":1,"host_strain_id":1,"host":"BL21(DE3)","medium_id":3,"medium":"TB","culture_volume_l":2.0,"induction":"IPTG 0.5 mM","temperature_c":18.0,"harvest_date":"2026-09-21","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"7424523d-a292-49a9-b79a-13a859e86db5"}',1);
INSERT INTO "audit_events" VALUES(10,'2026-10-12T11:09:51.082Z','physical_samples',3,'insert',NULL,'{"id":3,"sample_code":"DEMO001-E002-PEL01","sample_type":"Expression pellet","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":null,"label":"Pellet tube 1","amount_value":12.4,"amount_unit":"g","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"5af8383d-fe0d-4b10-b2e5-eb9664925528"}',1);
INSERT INTO "audit_events" VALUES(11,'2026-10-12T11:09:51.082Z','physical_samples',4,'insert',NULL,'{"id":4,"sample_code":"DEMO001-E002-PEL02","sample_type":"Expression pellet","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":null,"label":"Pellet tube 2","amount_value":11.9,"amount_unit":"g","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"25d61d1b-3ff0-4bd2-9999-1a3249b0604e"}',1);
INSERT INTO "audit_events" VALUES(12,'2026-10-12T11:09:51.093Z','reporting_metadata:expressions',2,'insert',NULL,'{"entity_type":"expressions","record_id":2,"revision":1,"fields_json":"{\"expression_system\": \"bacterial\", \"scale\": \"scale_up\", \"outcome\": \"success\", \"total_expression\": \"high\", \"expression_assay\": \"SDS-PAGE of cleared lysate\", \"medium_composition\": \"Terrific Broth, 0.4% glycerol\", \"pre_induction_temperature_c\": 37.0, \"induction_od600\": 0.8, \"inducer\": \"IPTG\", \"inducer_concentration\": 0.5, \"inducer_unit\": \"mM\", \"agitation_rpm\": 180.0, \"vessel_type\": \"2.5 L baffled flask, 1 L culture\", \"post_induction_h\": 16.0, \"lysis_buffer\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM\", \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(13,'2026-10-12T11:09:51.099Z','purifications',1,'insert',NULL,'{"id":1,"purification_id":"DEMO001-E002-PUR01","expression_batch_id":2,"source_pool_id":null,"purification_date":"2026-09-22","starting_material":"Pellet tube 1 (12.4 g)","workflow_summary":"Lysis → IMAC → TEV → SEC","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"48aa508f-ea3f-49b8-9778-a40a20be14a6"}',1);
INSERT INTO "audit_events" VALUES(14,'2026-10-12T11:09:51.105Z','operations',1,'insert',NULL,'{"id":1,"purification_id":1,"operation_no":1,"operation_type":"Cell lysis","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"Cell lysis\",\"lysis_method\":\"Sonication\",\"instrument\":\"Sonics & Materials Vibra-Cell\",\"starting_volume_ml\":60,\"output\":\"Lysate\"}","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"d044a282-e725-4cf5-be7d-5fd9d272246b"}',1);
INSERT INTO "audit_events" VALUES(15,'2026-10-12T11:09:51.111Z','operations',2,'insert',NULL,'{"id":2,"purification_id":1,"operation_no":2,"operation_type":"Centrifugation","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"Centrifugation\",\"centrifugation_purpose\":\"Clarification\",\"centrifuge_name\":\"Beckman Coulter Avanti J-15R\",\"rcf_xg\":40000,\"duration_min\":45,\"temperature_c\":4}","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"3f1240e8-245a-4f4b-835c-4c88625016a8"}',1);
INSERT INTO "audit_events" VALUES(16,'2026-10-12T11:09:51.117Z','operations',3,'insert',NULL,'{"id":3,"purification_id":1,"operation_no":3,"operation_type":"FPLC chromatography","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"FPLC chromatography\",\"fplc_technique\":\"Affinity\",\"fplc_system\":\"ÄKTA Pure\",\"column_name\":\"HisTrap HP, 5 ml\",\"flow_rate_ml_min\":5,\"buffer_a\":\"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\",\"buffer_b\":\"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM\"}","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"eb304dde-44fb-4091-a152-18f4967dce2d"}',1);
INSERT INTO "audit_events" VALUES(17,'2026-10-12T11:09:51.127Z','reporting_metadata:operations',3,'insert',NULL,'{"entity_type":"operations","record_id":3,"revision":1,"fields_json":"{\"buffer_composition\": \"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM\", \"output_target_mass_mg\": 38.0, \"measurement_method\": \"A280, ε = 28880 M⁻¹ cm⁻¹\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(18,'2026-10-12T11:09:51.133Z','operations',4,'insert',NULL,'{"id":4,"purification_id":1,"operation_no":4,"operation_type":"FPLC chromatography","custom_operation_name":null,"notes":null,"details_json":"{\"purification_id\":1,\"operation_type\":\"FPLC chromatography\",\"fplc_technique\":\"Size-exclusion (SEC)\",\"fplc_system\":\"ÄKTA Pure\",\"column_name\":\"HiLoad 16/600 Superdex 200 pg\",\"flow_rate_ml_min\":1,\"buffer_a\":\"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"4459e958-9682-4bed-b897-c3a3d9582874"}',1);
INSERT INTO "audit_events" VALUES(19,'2026-10-12T11:09:51.143Z','reporting_metadata:operations',4,'insert',NULL,'{"entity_type":"operations","record_id":4,"revision":1,"fields_json":"{\"output_target_mass_mg\": 21.0, \"measurement_method\": \"A280, ε = 28880 M⁻¹ cm⁻¹\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(20,'2026-10-12T11:09:51.150Z','pools',1,'insert',NULL,'{"id":1,"pool_id":"DEMO001-E002-PUR01-P01","purification_id":1,"parent_pool_id":null,"source_operation_id":null,"label":"IMAC eluate","volume_ml":15.0,"concentration_mg_ml":2.5,"buffer":null,"status":"Used","destination":null,"notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"d0d00fff-784a-4469-bbe1-83e87970e24a"}',1);
INSERT INTO "audit_events" VALUES(21,'2026-10-12T11:09:51.150Z','physical_samples',5,'insert',NULL,'{"id":5,"sample_code":"DEMO001-E002-PUR01-P01","sample_type":"Purification pool","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":1,"label":"IMAC eluate","amount_value":15.0,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"25b8d5dd-b9c4-466e-bb90-8c3b8c2d185a"}',1);
INSERT INTO "audit_events" VALUES(22,'2026-10-12T11:09:51.157Z','pools',2,'insert',NULL,'{"id":2,"pool_id":"DEMO001-E002-PUR01-P02","purification_id":1,"parent_pool_id":1,"source_operation_id":null,"label":"SEC peak 2","volume_ml":3.5,"concentration_mg_ml":6.0,"buffer":"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM","status":"Stored","destination":null,"notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"0e43f0cd-3046-42c5-a2aa-eeb0a9c537a3"}',1);
INSERT INTO "audit_events" VALUES(23,'2026-10-12T11:09:51.157Z','physical_samples',6,'insert',NULL,'{"id":6,"sample_code":"DEMO001-E002-PUR01-P02-A01","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 1","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"1671a144-8a35-43b0-8953-f8aee03cb0d0"}',1);
INSERT INTO "audit_events" VALUES(24,'2026-10-12T11:09:51.157Z','physical_samples',7,'insert',NULL,'{"id":7,"sample_code":"DEMO001-E002-PUR01-P02-A02","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 2","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"7eba2a9a-9dd5-4eae-9f0f-6b8a33a9d492"}',1);
INSERT INTO "audit_events" VALUES(25,'2026-10-12T11:09:51.157Z','physical_samples',8,'insert',NULL,'{"id":8,"sample_code":"DEMO001-E002-PUR01-P02-A03","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 3","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"c27fab33-9304-4bab-958d-259433550f54"}',1);
INSERT INTO "audit_events" VALUES(26,'2026-10-12T11:09:51.157Z','physical_samples',9,'insert',NULL,'{"id":9,"sample_code":"DEMO001-E002-PUR01-P02-A04","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 4","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"204df10c-5525-420e-bf84-7ca52e646d1e"}',1);
INSERT INTO "audit_events" VALUES(27,'2026-10-12T11:09:51.157Z','physical_samples',10,'insert',NULL,'{"id":10,"sample_code":"DEMO001-E002-PUR01-P02-A05","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 5","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"febbaf4c-a061-4f24-b792-5f7cd9203dd0"}',1);
INSERT INTO "audit_events" VALUES(28,'2026-10-12T11:09:51.158Z','physical_samples',11,'insert',NULL,'{"id":11,"sample_code":"DEMO001-E002-PUR01-P02-A06","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 6","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"5571ff56-df65-4a43-8906-a02ea916bcff"}',1);
INSERT INTO "audit_events" VALUES(29,'2026-10-12T11:09:51.158Z','physical_samples',12,'insert',NULL,'{"id":12,"sample_code":"DEMO001-E002-PUR01-P02-A07","sample_type":"Purification pool aliquot","construct_id":1,"plate_id":null,"expression_batch_id":2,"pool_id":2,"label":"DEMO001-E002-PUR01-P02 aliquot 7","amount_value":0.5,"amount_unit":"mL","notes":null,"created_at":"2026-10-12T11:09:51Z","uid":"b1e7ee1d-ac1f-4df2-ba05-ddcf016c1bda"}',1);
INSERT INTO "audit_events" VALUES(30,'2026-10-12T11:09:51.168Z','reporting_metadata:pools',1,'insert',NULL,'{"entity_type":"pools","record_id":1,"revision":1,"fields_json":"{\"sample_role\": \"intermediate\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(31,'2026-10-12T11:09:51.177Z','reporting_metadata:pools',2,'insert',NULL,'{"entity_type":"pools","record_id":2,"revision":1,"fields_json":"{\"sample_role\": \"final\", \"purity_percent\": 95.0, \"purity_method\": \"SDS-PAGE densitometry\", \"purity_assessed_after_step\": \"SEC\", \"aggregation_status\": \"monodisperse\", \"tm_c\": 52.5, \"stability_method\": \"nanoDSF\", \"ms_identity_confirmed\": \"yes\", \"identity_method\": \"Intact mass MS\", \"identity_result\": \"confirmed\", \"concentration_method\": \"A280, ε = 28880 M⁻¹ cm⁻¹\", \"storage_temperature_c\": -80.0, \"buffer_composition\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(32,'2026-10-12T11:09:51.186Z','reporting_metadata:purifications',1,'insert',NULL,'{"entity_type":"purifications","record_id":1,"revision":1,"fields_json":"{\"outcome\": \"success\", \"purified\": \"yes\", \"purification_outcome_method\": \"SDS-PAGE, Coomassie\", \"right_size\": \"yes\", \"yield_method\": \"A280 of pooled IMAC eluate\", \"step2_yield_method\": \"A280 of SEC peak\", \"tag_removal\": \"TEV protease, overnight at 4 °C, reverse IMAC\", \"final_buffer_composition\": \"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM\", \"recorded_by\": \"Josiah Carberry (ORCID test record)\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(33,'2026-10-12T11:09:51.202Z','equipment_instances',1,'insert',NULL,'{"id":1,"equipment_model_id":1,"asset_tag":"CEN-01","display_name":"Floor centrifuge","serial_number":null,"storage_location_id":20,"status":"Active","notes":null,"last_service_date":null,"next_service_due":"2026-10-24","uid":"983a20c6-9639-46f9-b144-611c49aeb382"}',1);
INSERT INTO "audit_events" VALUES(34,'2026-10-12T11:09:51.208Z','equipment_instances',2,'insert',NULL,'{"id":2,"equipment_model_id":2,"asset_tag":"AKTA-01","display_name":"ÄKTA Pure 1","serial_number":null,"storage_location_id":20,"status":"Active","notes":null,"last_service_date":null,"next_service_due":"2027-03-21","uid":"6040b2fb-e79a-4683-93ac-224640a328fe"}',1);
INSERT INTO "audit_events" VALUES(35,'2026-10-12T11:09:51.212Z','equipment_instances',3,'insert',NULL,'{"id":3,"equipment_model_id":12,"asset_tag":"SON-01","display_name":"Sonicator","serial_number":null,"storage_location_id":20,"status":"In repair","notes":null,"last_service_date":null,"next_service_due":null,"uid":"0ff03a95-a1f9-4704-9ef1-81ffd08e0b66"}',1);
INSERT INTO "audit_events" VALUES(36,'2026-10-12T11:09:51.222Z','column_instances',1,'insert',NULL,'{"id":1,"column_model_id":21,"asset_tag":"SEC-200-01","serial_number":null,"first_used_date":null,"run_count":41,"storage_location_id":21,"status":"Active","notes":null,"last_cleaned_date":"2026-09-22","uid":"ab82fb8b-de6f-4a07-80f5-1d5cddca1568"}',1);
INSERT INTO "audit_events" VALUES(37,'2026-10-12T11:09:51.227Z','constructs',2,'insert',NULL,'{"id":2,"internal_id":"DEMO002","target_name":"Demo receptor ectodomain","description":"Synthetic demo record","domain_boundaries":"Q25-T410","source_organism":"Homo sapiens","plasmid_name":null,"vector_backbone":"pcDNA3.4","cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":"Twin-Strep","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"","sequence_length":null,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"f1605e51-f364-49bb-a8bf-689263f230ac"}',1);
INSERT INTO "audit_events" VALUES(38,'2026-10-12T11:09:51.237Z','reporting_metadata:constructs',2,'insert',NULL,'{"entity_type":"constructs","record_id":2,"revision":1,"fields_json":"{\"localisation\": \"secreted\", \"confidential\": \"yes\", \"sequence_scope\": \"unknown\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(39,'2026-10-12T11:09:51.243Z','expression_batches',3,'insert',NULL,'{"id":3,"expression_id":"DEMO002-E001","construct_id":2,"source_type":"Other / direct","source_plate_id":null,"host_strain_id":11,"host":"Expi293F","medium_id":11,"medium":"Expi293 Expression Medium","culture_volume_l":0.5,"induction":null,"temperature_c":37.0,"harvest_date":"2026-10-02","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"f3dbef0a-de68-4401-9f60-31d84bafb416"}',1);
INSERT INTO "audit_events" VALUES(40,'2026-10-12T11:09:51.253Z','reporting_metadata:expressions',3,'insert',NULL,'{"entity_type":"expressions","record_id":3,"revision":1,"fields_json":"{\"expression_system\": \"mammalian\", \"scale\": \"scale_up\", \"transfection_method\": \"ExpiFectamine, 1 µg DNA per mL\", \"cell_density_per_ml\": 3000000.0, \"agitation_rpm\": 125.0, \"vessel_type\": \"2 L shake flask\", \"post_induction_h\": 120.0, \"outcome\": \"not_assessed\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(41,'2026-10-12T11:09:51.259Z','constructs',3,'insert',NULL,'{"id":3,"internal_id":"DEMO003","target_name":"Demo kinase domain, short boundaries","description":"Synthetic demo record (invented sequence)","domain_boundaries":"S30-L250","source_organism":"Homo sapiens","plasmid_name":null,"vector_backbone":"pET28b","cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":"Strep-tag II","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"MASWSHPQFEKGSGLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQ","sequence_length":234,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"0393f586-abb7-407c-96ff-29a42ff76cd7"}',1);
INSERT INTO "audit_events" VALUES(42,'2026-10-12T11:09:51.269Z','reporting_metadata:constructs',3,'insert',NULL,'{"entity_type":"constructs","record_id":3,"revision":1,"fields_json":"{\"sequence_scope\": \"full_expressed\", \"ncbi_taxonomy_id\": \"9606\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(43,'2026-10-12T11:09:51.275Z','expression_batches',4,'insert',NULL,'{"id":4,"expression_id":"DEMO003-E001","construct_id":3,"source_type":null,"source_plate_id":null,"host_strain_id":1,"host":"BL21(DE3)","medium_id":3,"medium":"TB","culture_volume_l":0.05,"induction":"IPTG 0.2 mM","temperature_c":18.0,"harvest_date":"2026-09-30","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"43dadba2-dbf9-4102-8363-26bbed200d5b"}',1);
INSERT INTO "audit_events" VALUES(44,'2026-10-12T11:09:51.285Z','reporting_metadata:expressions',4,'insert',NULL,'{"entity_type":"expressions","record_id":4,"revision":1,"fields_json":"{\"expression_system\": \"bacterial\", \"scale\": \"small_scale_screen\", \"outcome\": \"success\", \"total_expression\": \"medium\", \"expression_assay\": \"SDS-PAGE of cleared lysate\", \"inducer\": \"IPTG\", \"inducer_concentration\": 0.2, \"inducer_unit\": \"mM\", \"pre_induction_temperature_c\": 37.0, \"post_induction_h\": 16.0, \"vessel_type\": \"24-well block, 3 mL\"}","updated_at":"2026-10-12T11:09:51Z"}',1);
INSERT INTO "audit_events" VALUES(45,'2026-10-12T11:09:51.291Z','people',2,'insert',NULL,'{"id":2,"uid":"5faee669-adfe-4d6f-a036-8e297f32f0be","display_name":"Ana Testa","orcid":null,"google_scholar_id":"AbCdEfGhIjKl","email":null,"affiliation":null,"ror_id":null,"role":null,"orcid_status":null,"orcid_public_name":null,"orcid_checked_at":null,"share_in_exports":1,"active":1,"notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z"}',NULL);
INSERT INTO "audit_events" VALUES(46,'2026-10-12T11:09:51.317Z','constructs',3,'update','{"id":3,"internal_id":"DEMO003","target_name":"Demo kinase domain, short boundaries","description":"Synthetic demo record (invented sequence)","domain_boundaries":"S30-L250","source_organism":"Homo sapiens","plasmid_name":null,"vector_backbone":"pET28b","cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":"Strep-tag II","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"MASWSHPQFEKGSGLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQ","sequence_length":234,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"0393f586-abb7-407c-96ff-29a42ff76cd7"}','{"id":3,"internal_id":"DEMO003","target_name":"Demo kinase domain, short boundaries","description":"Synthetic demo record (invented sequence)","domain_boundaries":"S30-L250","source_organism":"Homo sapiens","plasmid_name":null,"vector_backbone":"pET28b","cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":"Strep-tag II","n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"MASWSHPQFEKGSGLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQ","sequence_length":234,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":"Demo","notes":"edited in v0.4.0 by Ana","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"0393f586-abb7-407c-96ff-29a42ff76cd7"}',2);
INSERT INTO "audit_events" VALUES(47,'2026-10-12T11:09:51.324Z','constructs',4,'insert',NULL,'{"id":4,"internal_id":"TMP1","target_name":"to delete","description":null,"domain_boundaries":null,"source_organism":null,"plasmid_name":null,"vector_backbone":null,"cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":null,"n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"","sequence_length":null,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":null,"notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"a5a8bd62-6a74-4438-9ee4-f0c4db5c487c"}',2);
INSERT INTO "audit_events" VALUES(48,'2026-10-12T11:09:51.331Z','constructs',4,'delete','{"id":4,"internal_id":"TMP1","target_name":"to delete","description":null,"domain_boundaries":null,"source_organism":null,"plasmid_name":null,"vector_backbone":null,"cloning_sites":null,"antibiotic_resistance":null,"tag_fusion":null,"n_terminal_sequence":null,"c_terminal_sequence":null,"sequence":"","sequence_length":null,"molecular_weight_kda":null,"extinction_coefficient":null,"theoretical_pi":null,"cleavage_protease":null,"cleavage_site":null,"processing_notes":null,"client":null,"project":null,"notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"a5a8bd62-6a74-4438-9ee4-f0c4db5c487c"}',NULL,2);
INSERT INTO "audit_events" VALUES(49,'2026-10-12T11:09:51.338Z','expression_batches',4,'update','{"id":4,"expression_id":"DEMO003-E001","construct_id":3,"source_type":null,"source_plate_id":null,"host_strain_id":1,"host":"BL21(DE3)","medium_id":3,"medium":"TB","culture_volume_l":0.05,"induction":"IPTG 0.2 mM","temperature_c":18.0,"harvest_date":"2026-09-30","notes":null,"created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"43dadba2-dbf9-4102-8363-26bbed200d5b"}','{"id":4,"expression_id":"DEMO003-E001","construct_id":3,"source_type":null,"source_plate_id":null,"host_strain_id":1,"host":"BL21(DE3)","medium_id":3,"medium":"TB","culture_volume_l":0.05,"induction":"IPTG 0.2 mM","temperature_c":18.0,"harvest_date":"2026-09-30","notes":"expression edited in v0.4.0","created_at":"2026-10-12T11:09:51Z","updated_at":"2026-10-12T11:09:51Z","uid":"43dadba2-dbf9-4102-8363-26bbed200d5b"}',2);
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
INSERT INTO "column_instances" VALUES(1,21,'SEC-200-01',NULL,NULL,41,21,'Active',NULL,'2026-09-22','ab82fb8b-de6f-4a07-80f5-1d5cddca1568');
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
INSERT INTO "constructs" VALUES(1,'DEMO001','Demo kinase domain','Synthetic demo record (invented sequence)','K12-E280','Homo sapiens','pDEMO-KD','pET28b',NULL,'Kanamycin','His6-TEV',NULL,NULL,'MGSSHHHHHHSSGENLYFQGSRELVLMTVRYDYKKLHSLLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQRKAPLVQMSKGNAEMLLSVVTIFPVNLDILR',290,32.737,28880.0,9.26,'TEV',NULL,NULL,NULL,'Demo',NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','80db9667-8277-4b48-9e7c-9a7010de82c4');
INSERT INTO "constructs" VALUES(2,'DEMO002','Demo receptor ectodomain','Synthetic demo record','Q25-T410','Homo sapiens',NULL,'pcDNA3.4',NULL,NULL,'Twin-Strep',NULL,NULL,'',NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Demo',NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','f1605e51-f364-49bb-a8bf-689263f230ac');
INSERT INTO "constructs" VALUES(3,'DEMO003','Demo kinase domain, short boundaries','Synthetic demo record (invented sequence)','S30-L250','Homo sapiens',NULL,'pET28b',NULL,NULL,'Strep-tag II',NULL,NULL,'MASWSHPQFEKGSGLTPSSIPSLICAKARESRIASYFIFEDGQGVGSGPLKAPERLLEEINWKFPLEATPGGIHRGYLLLTRHLSPTKWIGVLQTHLVILLSALDSRSAVFLYFRPKHINIYCTYRKFIFIPVVLQLGMELSMLFISYGHDETQAANMYKVISLVIGVDQFIILSTLSHLMYATEEIVSRIFPSVLQIVVDVHTPIVAMQYLGRDPTGNIVARAILLVTRKSDQ',234,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Demo','edited in v0.4.0 by Ana','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','0393f586-abb7-407c-96ff-29a42ff76cd7');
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
INSERT INTO "equipment_instances" VALUES(1,1,'CEN-01','Floor centrifuge',NULL,20,'Active',NULL,NULL,'2026-10-24','983a20c6-9639-46f9-b144-611c49aeb382');
INSERT INTO "equipment_instances" VALUES(2,2,'AKTA-01','ÄKTA Pure 1',NULL,20,'Active',NULL,NULL,'2027-03-21','6040b2fb-e79a-4683-93ac-224640a328fe');
INSERT INTO "equipment_instances" VALUES(3,12,'SON-01','Sonicator',NULL,20,'In repair',NULL,NULL,NULL,'0ff03a95-a1f9-4704-9ef1-81ffd08e0b66');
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
INSERT INTO "equipment_models" VALUES(6,3,3,'NanoDrop One',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(7,3,3,'NanoDrop 2000 / 2000c',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(8,4,3,'BioSpectrometer',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(9,5,3,'DS-11 / DS-11 FX+',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(10,6,3,'NanoPhotometer N60 / NP80',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(11,7,5,'EmulsiFlex-C5',NULL,NULL,'{}',NULL);
INSERT INTO "equipment_models" VALUES(12,8,4,'Vibra-Cell',NULL,NULL,'{}',NULL);
CREATE TABLE equipment_rotor_compatibility (
    equipment_model_id INTEGER NOT NULL REFERENCES equipment_models(id) ON DELETE CASCADE,
    rotor_model_id INTEGER NOT NULL REFERENCES rotor_models(id) ON DELETE CASCADE,
    PRIMARY KEY(equipment_model_id, rotor_model_id)
);
INSERT INTO "equipment_rotor_compatibility" VALUES(1,1);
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
INSERT INTO "expression_batches" VALUES(1,'DEMO001-E001',1,'Plate / colony',1,1,'BL21(DE3)',1,'LB',0.05,'IPTG 1 mM',37.0,'2026-09-14',NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','88c39856-352d-40a6-8bdb-6a135bccc7df');
INSERT INTO "expression_batches" VALUES(2,'DEMO001-E002',1,'Plate / colony',1,1,'BL21(DE3)',3,'TB',2.0,'IPTG 0.5 mM',18.0,'2026-09-21',NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','7424523d-a292-49a9-b79a-13a859e86db5');
INSERT INTO "expression_batches" VALUES(3,'DEMO002-E001',2,'Other / direct',NULL,11,'Expi293F',11,'Expi293 Expression Medium',0.5,NULL,37.0,'2026-10-02',NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','f3dbef0a-de68-4401-9f60-31d84bafb416');
INSERT INTO "expression_batches" VALUES(4,'DEMO003-E001',3,NULL,NULL,1,'BL21(DE3)',3,'TB',0.05,'IPTG 0.2 mM',18.0,'2026-09-30','expression edited in v0.4.0','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','43dadba2-dbf9-4102-8363-26bbed200d5b');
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
INSERT INTO "lookup_values" VALUES(1,'Hosts','BL21(DE3)','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(2,'Hosts','Rosetta2(DE3)','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(3,'Hosts','SHuffle T7','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(4,'Hosts','HEK293','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(5,'Hosts','Sf9','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(6,'Antibiotics','Kanamycin','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(7,'Antibiotics','Ampicillin','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(8,'Antibiotics','Streptomycin','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(9,'Antibiotics','Chloramphenicol','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(10,'Media','LB','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(11,'Media','2xYT','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(12,'Media','TB','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(13,'Media','Auto-induction','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(14,'Media','LB agar','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(15,'Media','2xYT agar','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(16,'Storage units','-80°C freezer','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(17,'Storage units','-20°C freezer','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(18,'Storage units','4°C fridge','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(19,'Storage units','Cold room','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(20,'Storage units','Room-temperature cabinet','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(21,'Operation types','Cell lysis','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(22,'Operation types','Centrifugation','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(23,'Operation types','Filtration','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(24,'Operation types','FPLC chromatography','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(25,'Operation types','Buffer exchange / dialysis','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(26,'Operation types','QC / analytics','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(27,'Operation types','Storage','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(28,'Operation types','Other / free text','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(29,'Manufacturers','Cytiva','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(30,'Manufacturers','Beckman Coulter','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(31,'Manufacturers','Thermo Scientific','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(32,'Manufacturers','Eppendorf','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(33,'Manufacturers','DeNovix','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(34,'Manufacturers','Implen','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(35,'Manufacturers','Avestin','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(36,'Manufacturers','Sonics & Materials','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(37,'Manufacturers','Sartorius','','2026-10-12T11:09:50Z');
INSERT INTO "lookup_values" VALUES(38,'Manufacturers','Merck / MilliporeSigma','','2026-10-12T11:09:50Z');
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
INSERT INTO "lysis_operations" VALUES(1,'Sonication',12,NULL,NULL,60.0,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,NULL,'Lysate');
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
INSERT INTO "operations" VALUES(1,1,1,'Cell lysis',NULL,NULL,'{"purification_id":1,"operation_type":"Cell lysis","lysis_method":"Sonication","instrument":"Sonics & Materials Vibra-Cell","starting_volume_ml":60,"output":"Lysate"}','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','d044a282-e725-4cf5-be7d-5fd9d272246b');
INSERT INTO "operations" VALUES(2,1,2,'Centrifugation',NULL,NULL,'{"purification_id":1,"operation_type":"Centrifugation","centrifugation_purpose":"Clarification","centrifuge_name":"Beckman Coulter Avanti J-15R","rcf_xg":40000,"duration_min":45,"temperature_c":4}','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','3f1240e8-245a-4f4b-835c-4c88625016a8');
INSERT INTO "operations" VALUES(3,1,3,'FPLC chromatography',NULL,NULL,'{"purification_id":1,"operation_type":"FPLC chromatography","fplc_technique":"Affinity","fplc_system":"ÄKTA Pure","column_name":"HisTrap HP, 5 ml","flow_rate_ml_min":5,"buffer_a":"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM","buffer_b":"pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 500 mM"}','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','eb304dde-44fb-4091-a152-18f4967dce2d');
INSERT INTO "operations" VALUES(4,1,4,'FPLC chromatography',NULL,NULL,'{"purification_id":1,"operation_type":"FPLC chromatography","fplc_technique":"Size-exclusion (SEC)","fplc_system":"ÄKTA Pure","column_name":"HiLoad 16/600 Superdex 200 pg","flow_rate_ml_min":1,"buffer_a":"pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"}','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','4459e958-9682-4bed-b897-c3a3d9582874');
CREATE TABLE outcome_definitions (
          id INTEGER PRIMARY KEY, stage TEXT NOT NULL, outcome TEXT NOT NULL, readout TEXT,
          definition TEXT NOT NULL, sort_order INTEGER NOT NULL DEFAULT 0, updated_at TEXT NOT NULL);
INSERT INTO "outcome_definitions" VALUES(1,'small_scale_screen','no_expression','SDS-PAGE of cleared lysate / affinity eluate','No band at the expected size. Example from EXPERT; replace with your lab''s threshold.',0,'2026-10-12T11:09:51Z');
INSERT INTO "outcome_definitions" VALUES(2,'small_scale_screen','low_yield','SDS-PAGE of affinity eluate','Weak band, or target not distinguishable from background contamination. Example from EXPERT; replace with your lab''s threshold.',1,'2026-10-12T11:09:51Z');
INSERT INTO "outcome_definitions" VALUES(3,'scale_up','low_yield','Final yield','Below the amount needed for the intended use (state mg/L). Example; replace with your lab''s threshold.',2,'2026-10-12T11:09:51Z');
INSERT INTO "outcome_definitions" VALUES(4,'purification','aggregated','Size-exclusion chromatography','Main peak in the void volume. Example from EXPERT; replace with your lab''s threshold.',3,'2026-10-12T11:09:51Z');
INSERT INTO "outcome_definitions" VALUES(5,'purification','degraded','SDS-PAGE or mass spectrometry','Lower-mass species or truncated mass. Example from EXPERT; replace with your lab''s threshold.',4,'2026-10-12T11:09:51Z');
INSERT INTO "outcome_definitions" VALUES(6,'quality_control','success','Purity and monodispersity','State the minimum purity (%) and SEC/DLS criterion your lab accepts.',5,'2026-10-12T11:09:51Z');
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
INSERT INTO "people" VALUES(1,'9ba684c2-0415-49e6-84e7-4d05f27f9288','Josiah Carberry (ORCID test record)','0000-0002-1825-0097',NULL,NULL,'Brown University','05gq02987','Demo user','format_checked',NULL,NULL,1,1,'Fictitious researcher that ORCID uses for testing. Replace with your lab members (People page).','2026-10-12T11:09:51Z','2026-10-12T11:09:51Z');
INSERT INTO "people" VALUES(2,'5faee669-adfe-4d6f-a036-8e297f32f0be','Ana Testa',NULL,'AbCdEfGhIjKl',NULL,NULL,NULL,NULL,NULL,NULL,NULL,1,1,NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z');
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
INSERT INTO "physical_samples" VALUES(1,'DEMO001-STK01','Plasmid DNA',1,NULL,NULL,NULL,'pDEMO-KD miniprep',NULL,NULL,'120 ng/µL','2026-10-12T11:09:51Z','ed352727-27dc-47bd-9ae4-070c055f65da');
INSERT INTO "physical_samples" VALUES(2,'DEMO001-PL01','Plate',1,1,NULL,NULL,'DEMO001-PL01',NULL,NULL,NULL,'2026-10-12T11:09:51Z','41a33686-077a-4a36-aec4-63cd9a0f7d3c');
INSERT INTO "physical_samples" VALUES(3,'DEMO001-E002-PEL01','Expression pellet',1,NULL,2,NULL,'Pellet tube 1',12.4,'g',NULL,'2026-10-12T11:09:51Z','5af8383d-fe0d-4b10-b2e5-eb9664925528');
INSERT INTO "physical_samples" VALUES(4,'DEMO001-E002-PEL02','Expression pellet',1,NULL,2,NULL,'Pellet tube 2',11.9,'g',NULL,'2026-10-12T11:09:51Z','25d61d1b-3ff0-4bd2-9999-1a3249b0604e');
INSERT INTO "physical_samples" VALUES(5,'DEMO001-E002-PUR01-P01','Purification pool',1,NULL,2,1,'IMAC eluate',15.0,'mL',NULL,'2026-10-12T11:09:51Z','25b8d5dd-b9c4-466e-bb90-8c3b8c2d185a');
INSERT INTO "physical_samples" VALUES(6,'DEMO001-E002-PUR01-P02-A01','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 1',0.5,'mL',NULL,'2026-10-12T11:09:51Z','1671a144-8a35-43b0-8953-f8aee03cb0d0');
INSERT INTO "physical_samples" VALUES(7,'DEMO001-E002-PUR01-P02-A02','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 2',0.5,'mL',NULL,'2026-10-12T11:09:51Z','7eba2a9a-9dd5-4eae-9f0f-6b8a33a9d492');
INSERT INTO "physical_samples" VALUES(8,'DEMO001-E002-PUR01-P02-A03','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 3',0.5,'mL',NULL,'2026-10-12T11:09:51Z','c27fab33-9304-4bab-958d-259433550f54');
INSERT INTO "physical_samples" VALUES(9,'DEMO001-E002-PUR01-P02-A04','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 4',0.5,'mL',NULL,'2026-10-12T11:09:51Z','204df10c-5525-420e-bf84-7ca52e646d1e');
INSERT INTO "physical_samples" VALUES(10,'DEMO001-E002-PUR01-P02-A05','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 5',0.5,'mL',NULL,'2026-10-12T11:09:51Z','febbaf4c-a061-4f24-b792-5f7cd9203dd0');
INSERT INTO "physical_samples" VALUES(11,'DEMO001-E002-PUR01-P02-A06','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 6',0.5,'mL',NULL,'2026-10-12T11:09:51Z','5571ff56-df65-4a43-8906-a02ea916bcff');
INSERT INTO "physical_samples" VALUES(12,'DEMO001-E002-PUR01-P02-A07','Purification pool aliquot',1,NULL,2,2,'DEMO001-E002-PUR01-P02 aliquot 7',0.5,'mL',NULL,'2026-10-12T11:09:51Z','b1e7ee1d-ac1f-4df2-ba05-ddcf016c1bda');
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
INSERT INTO "plates" VALUES(1,'DEMO001-PL01',1,'Transformation / selection plate',1,'BL21(DE3)',5,'LB agar',NULL,NULL,NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','ecc41265-9913-4613-91ff-25dd6393f6f4');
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
INSERT INTO "pools" VALUES(1,'DEMO001-E002-PUR01-P01',1,NULL,NULL,'IMAC eluate',15.0,2.5,NULL,'Used',NULL,NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','d0d00fff-784a-4469-bbe1-83e87970e24a');
INSERT INTO "pools" VALUES(2,'DEMO001-E002-PUR01-P02',1,1,NULL,'SEC peak 2',3.5,6.0,'pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM','Stored',NULL,NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','0e43f0cd-3046-42c5-a2aa-eeb0a9c537a3');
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
INSERT INTO "purifications" VALUES(1,'DEMO001-E002-PUR01',2,NULL,'2026-09-22','Pellet tube 1 (12.4 g)','Lysis → IMAC → TEV → SEC',NULL,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','48aa508f-ea3f-49b8-9778-a40a20be14a6');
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
INSERT INTO "reporting_metadata" VALUES('constructs',1,1,'{"gene_name": "DEMO1", "ncbi_taxonomy_id": "9606", "localisation": "intracellular", "sequence_scope": "full_expressed", "coding_dna_sequence": "ATGGGCAGCAGCCATCATCATCATCATCATAGCAGCGGCGAAAACCTGTATTTTCAGGGCAGCCGTGAACTGGTGCTGATGACCGTGCGTTATGATTATAAAAAACTGCATAGCCTGCTGACCCCGAGCAGCATTCCGAGCCTGATTTGCGCGAAAGCGCGTGAAAGCCGTATTGCGAGCTATTTTATTTTTGAAGATGGCCAGGGCGTGGGCAGCGGCCCGCTGAAAGCGCCGGAACGTCTGCTGGAAGAAATTAACTGGAAATTTCCGCTGGAAGCGACCCCGGGCGGCATTCATCGTGGCTATCTGCTGCTGACCCGTCATCTGAGCCCGACCAAATGGATTGGCGTGCTGCAGACCCATCTGGTGATTCTGCTGAGCGCGCTGGATAGCCGTAGCGCGGTGTTTCTGTATTTTCGTCCGAAACATATTAACATTTATTGCACCTATCGTAAATTTATTTTTATTCCGGTGGTGCTGCAGCTGGGCATGGAACTGAGCATGCTGTTTATTAGCTATGGCCATGATGAAACCCAGGCGGCGAACATGTATAAAGTGATTAGCCTGGTGATTGGCGTGGATCAGTTTATTATTCTGAGCACCCTGAGCCATCTGATGTATGCGACCGAAGAAATTGTGAGCCGTATTTTTCCGAGCGTGCTGCAGATTGTGGTGGATGTGCATACCCCGATTGTGGCGATGCAGTATCTGGGCCGTGATCCGACCGGCAACATTGTGGCGCGTGCGATTCTGCTGGTGACCCGTAAAAGCGATCAGCGTAAAGCGCCGCTGGTGCAGATGAGCAAAGGCAACGCGGAAATGCTGCTGAGCGTGGTGACCATTTTTCCGGTGAACCTGGATATTCTGCGTTAA", "sequence_verified": "yes", "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('expressions',1,1,'{"expression_system": "bacterial", "scale": "small_scale_screen", "outcome": "insoluble", "failure_reason": "Strong band in the pellet, none in the cleared lysate.", "total_expression": "none", "expression_assay": "SDS-PAGE of total vs cleared lysate, Coomassie", "pre_induction_temperature_c": 37.0, "induction_od600": 0.6, "inducer": "IPTG", "inducer_concentration": 1.0, "inducer_unit": "mM", "agitation_rpm": 220.0, "vessel_type": "24-well block, 3 mL", "post_induction_h": 4.0, "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('expressions',2,1,'{"expression_system": "bacterial", "scale": "scale_up", "outcome": "success", "total_expression": "high", "expression_assay": "SDS-PAGE of cleared lysate", "medium_composition": "Terrific Broth, 0.4% glycerol", "pre_induction_temperature_c": 37.0, "induction_od600": 0.8, "inducer": "IPTG", "inducer_concentration": 0.5, "inducer_unit": "mM", "agitation_rpm": 180.0, "vessel_type": "2.5 L baffled flask, 1 L culture", "post_induction_h": 16.0, "lysis_buffer": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; GLY, 5% (v/v); RED TCEP, 0.5 mM", "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('operations',3,1,'{"buffer_composition": "pH 7.5; BUFF HEPES, 50 mM; SALT NaCl, 500 mM; OTHER Imidazole, 20 mM", "output_target_mass_mg": 38.0, "measurement_method": "A280, ε = 28880 M⁻¹ cm⁻¹"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('operations',4,1,'{"output_target_mass_mg": 21.0, "measurement_method": "A280, ε = 28880 M⁻¹ cm⁻¹"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('pools',1,1,'{"sample_role": "intermediate"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('pools',2,1,'{"sample_role": "final", "purity_percent": 95.0, "purity_method": "SDS-PAGE densitometry", "purity_assessed_after_step": "SEC", "aggregation_status": "monodisperse", "tm_c": 52.5, "stability_method": "nanoDSF", "ms_identity_confirmed": "yes", "identity_method": "Intact mass MS", "identity_result": "confirmed", "concentration_method": "A280, ε = 28880 M⁻¹ cm⁻¹", "storage_temperature_c": -80.0, "buffer_composition": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('purifications',1,1,'{"outcome": "success", "purified": "yes", "purification_outcome_method": "SDS-PAGE, Coomassie", "right_size": "yes", "yield_method": "A280 of pooled IMAC eluate", "step2_yield_method": "A280 of SEC peak", "tag_removal": "TEV protease, overnight at 4 °C, reverse IMAC", "final_buffer_composition": "pH 7.5; BUFF HEPES, 20 mM; SALT NaCl, 150 mM; RED TCEP, 0.5 mM", "recorded_by": "Josiah Carberry (ORCID test record)"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('constructs',2,1,'{"localisation": "secreted", "confidential": "yes", "sequence_scope": "unknown"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('expressions',3,1,'{"expression_system": "mammalian", "scale": "scale_up", "transfection_method": "ExpiFectamine, 1 µg DNA per mL", "cell_density_per_ml": 3000000.0, "agitation_rpm": 125.0, "vessel_type": "2 L shake flask", "post_induction_h": 120.0, "outcome": "not_assessed"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('constructs',3,1,'{"sequence_scope": "full_expressed", "ncbi_taxonomy_id": "9606"}','2026-10-12T11:09:51Z');
INSERT INTO "reporting_metadata" VALUES('expressions',4,1,'{"expression_system": "bacterial", "scale": "small_scale_screen", "outcome": "success", "total_expression": "medium", "expression_assay": "SDS-PAGE of cleared lysate", "inducer": "IPTG", "inducer_concentration": 0.2, "inducer_unit": "mM", "pre_induction_temperature_c": 37.0, "post_induction_h": 16.0, "vessel_type": "24-well block, 3 mL"}','2026-10-12T11:09:51Z');
CREATE TABLE retired_ids (
    uid TEXT PRIMARY KEY,
    table_name TEXT NOT NULL,
    record_id INTEGER,
    local_code TEXT,
    retired_at TEXT NOT NULL
);
INSERT INTO "retired_ids" VALUES('a5a8bd62-6a74-4438-9ee4-f0c4db5c487c','constructs',4,'TMP1','2026-10-12T11:09:51Z');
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
INSERT INTO "sample_location_history" VALUES(1,1,5,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(2,2,7,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(3,3,10,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(4,4,11,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(5,6,13,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(6,7,14,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(7,8,15,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(8,9,16,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(9,10,17,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(10,11,18,'2026-10-12T11:09:51Z',NULL,'Initial location');
INSERT INTO "sample_location_history" VALUES(11,12,19,'2026-10-12T11:09:51Z','2026-10-12T11:09:51Z','Initial location');
INSERT INTO "sample_location_history" VALUES(12,12,25,'2026-10-12T11:09:51Z',NULL,'Moved in v0.4.0');
CREATE TABLE schema_version (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);
INSERT INTO "schema_version" VALUES('0.4.0','2026-10-12T11:09:50Z');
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
INSERT INTO "storage_locations" VALUES(22,NULL,'Site / lab','Lab 2',NULL,NULL);
INSERT INTO "storage_locations" VALUES(23,22,'Storage unit','-80 B',NULL,NULL);
INSERT INTO "storage_locations" VALUES(24,23,'Box','Moved box',NULL,NULL);
INSERT INTO "storage_locations" VALUES(25,24,'Position','C3',NULL,NULL);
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
INSERT INTO "sqlite_sequence" VALUES('manufacturers',24);
INSERT INTO "sqlite_sequence" VALUES('equipment_categories',19);
INSERT INTO "sqlite_sequence" VALUES('separation_techniques',32);
INSERT INTO "sqlite_sequence" VALUES('media',13);
INSERT INTO "sqlite_sequence" VALUES('antibiotics',7);
INSERT INTO "sqlite_sequence" VALUES('host_strains',13);
INSERT INTO "sqlite_sequence" VALUES('lookup_values',38);
INSERT INTO "sqlite_sequence" VALUES('equipment_models',12);
INSERT INTO "sqlite_sequence" VALUES('rotor_models',1);
INSERT INTO "sqlite_sequence" VALUES('column_models',25);
INSERT INTO "sqlite_sequence" VALUES('people',2);
INSERT INTO "sqlite_sequence" VALUES('constructs',4);
INSERT INTO "sqlite_sequence" VALUES('physical_samples',12);
INSERT INTO "sqlite_sequence" VALUES('storage_locations',25);
INSERT INTO "sqlite_sequence" VALUES('sample_location_history',12);
INSERT INTO "sqlite_sequence" VALUES('plates',1);
INSERT INTO "sqlite_sequence" VALUES('plate_antibiotics',1);
INSERT INTO "sqlite_sequence" VALUES('expression_batches',4);
INSERT INTO "sqlite_sequence" VALUES('expression_antibiotics',2);
INSERT INTO "sqlite_sequence" VALUES('starter_cultures',1);
INSERT INTO "sqlite_sequence" VALUES('expression_pellets',2);
INSERT INTO "sqlite_sequence" VALUES('purifications',1);
INSERT INTO "sqlite_sequence" VALUES('operations',4);
INSERT INTO "sqlite_sequence" VALUES('fplc_methods',2);
INSERT INTO "sqlite_sequence" VALUES('pools',2);
INSERT INTO "sqlite_sequence" VALUES('pool_aliquots',8);
INSERT INTO "sqlite_sequence" VALUES('equipment_instances',3);
INSERT INTO "sqlite_sequence" VALUES('column_instances',1);
COMMIT;
