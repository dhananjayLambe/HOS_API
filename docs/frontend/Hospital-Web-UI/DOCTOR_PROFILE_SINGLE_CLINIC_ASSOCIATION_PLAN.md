# Doctor Profile Single Clinic Association

## Outcome

The doctor profile Clinic tab shows the clinic already linked at registration. Doctors cannot add another clinic from Profile.

## UI

- Clinic Association stays on the Clinic tab as a read-only list of linked clinic names.
- The Add a clinic dropdown and Add clinic button are removed.
- If no clinic is linked, the tab shows that the clinic is chosen during registration.
- Services Offered on the same tab is unchanged.
- Dashboard copy for a missing clinic no longer tells the doctor to add a clinic from Profile.

## API

`PATCH /api/doctor/profile/` clinic updates are unchanged. This work only removes the profile UI that added clinics after login.

## Related living docs

- [WORKFLOWS.md](../../../Hospital-Management-API/doctor/docs/WORKFLOWS.md)
- [CHANGELOG.md](../../../Hospital-Management-API/doctor/docs/CHANGELOG.md)
