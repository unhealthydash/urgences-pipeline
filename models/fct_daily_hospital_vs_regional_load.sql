-- Step 1: Roll up individual FHIR/HL7 patient visits to the Weekly (Monday) + Department grain
WITH weekly_hospital_admissions AS (
    SELECT
        -- Snap every visit date to the Monday of its week to match Odissé's weekly grain
        CAST(DATE_TRUNC('week', CAST(visit_date AS DATE)) AS DATE) AS visit_date,
        department_code,
        -- TODO 1: Count how many encounters happened (using encounter_id),
        -- aliased as hospital_patient_visits
        COUNT(encounter_id) AS hospital_patient_visits
    FROM public.fct_er_encounters
    -- TODO 2: Group by the truncated Monday date expression AND department_code
    GROUP BY CAST(DATE_TRUNC('week', CAST(visit_date AS DATE)) AS DATE), department_code
)

-- Step 2: Join our hospital's weekly load with the official Santé publique France Odissé regional baseline
SELECT
    h.visit_date,
    h.department_code,
    h.hospital_patient_visits,
    r.er_rate AS regional_odisse_covid_er_rate
FROM weekly_hospital_admissions h
LEFT JOIN public.raw_er_visits r
    ON h.visit_date = r.visit_date
    AND h.department_code = r.department_code