# Rizz.ai — Entity Relationship Design

## 1. Overview

Rizz.ai uses a relational PostgreSQL database to manage organizations, users, plants, departments, candidates, resumes, skills, vacancies, and recruitment applications.

The initial release supports one organization while maintaining an organization-aware design for future expansion.

## 2. Core Relationships

### Organization
- One organization has many users.
- One organization has many plants.
- One organization has many departments.
- One organization has many candidates.
- One organization has many vacancies.
- One organization has many skills.

### Users and Roles
- One organization has many users.
- Users can have multiple roles.
- Roles can be assigned to multiple users.
- The user_roles table connects users and roles.

### Plants and Departments
- An organization has multiple plants and departments.
- A department can operate across multiple plants.
- The department_plants table connects departments and plants.

### Candidates and Resumes
- One organization has many candidates.
- One candidate can have multiple resume documents.
- Each resume document belongs to one candidate.
- A resume document records its uploader.

### Candidates and Skills
- One candidate can have multiple skills.
- One skill can belong to multiple candidates.
- The candidate_skills table connects candidates and skills.
- Skill records can include extraction source, confidence, and verification information.

### Vacancies and Applications
- One organization has multiple vacancies.
- Each vacancy belongs to a department.
- One candidate can apply to multiple vacancies.
- One vacancy can receive applications from multiple candidates.
- The applications table connects candidates and vacancies.

### Candidate Notes
- One candidate can have multiple notes.
- Each note records the user who created it.

### Audit Logs
- An organization can have multiple audit log records.
- Audit logs record important user and system actions.
- Audit records should be append-only.

## 3. Relationship Summary

| Parent | Child | Relationship |
|---|---|---|
| organizations | users | One-to-many |
| organizations | plants | One-to-many |
| organizations | departments | One-to-many |
| organizations | candidates | One-to-many |
| organizations | skills | One-to-many |
| organizations | vacancies | One-to-many |
| users | user_roles | One-to-many |
| roles | user_roles | One-to-many |
| departments | department_plants | One-to-many |
| plants | department_plants | One-to-many |
| candidates | resume_documents | One-to-many |
| candidates | candidate_skills | One-to-many |
| skills | candidate_skills | One-to-many |
| candidates | applications | One-to-many |
| vacancies | applications | One-to-many |
| candidates | candidate_notes | One-to-many |
| users | candidate_notes | One-to-many |

## 4. Data Integrity Rules

1. Every tenant-owned record must belong to the correct organization.
2. Cross-organization relationships must be prevented.
3. A candidate can have multiple resume versions.
4. Duplicate candidate records must be detected before merging.
5. A candidate can apply to multiple vacancies.
6. Skill verification must record who verified it.
7. Resume files must not be stored directly in PostgreSQL.
8. Sensitive operations must be recorded in audit logs.
9. Deleting a candidate must not silently destroy required audit history.

## 5. Future Extensions

The following relationships may be introduced in later releases:

- Application stage history.
- Interview records and feedback.
- Offer and joining records.
- Skill evidence history.
- Employee skills and workforce planning.

These are intentionally excluded from the initial database implementation.