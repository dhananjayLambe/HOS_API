# Super Admin Clinic Management UI

Clinic Management lives under `/super-admin-dashboard/clinics/`.

## Pages

- List: search by name, city, and pincode; filter by pending, approved, rejected, and access status; paginate results
- Detail: clinic information, address, profile, administrator, KYA status, approval history, and access status

## Actions

- Approve a pending clinic
- Reject a pending clinic with a required reason
- Activate access for an approved clinic
- Deactivate access for an approved clinic with a required reason

Invalid actions stay hidden. State-changing actions ask for confirmation and show the API error beside the buttons.
