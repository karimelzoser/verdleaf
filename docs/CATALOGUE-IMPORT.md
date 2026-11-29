# Align the database catalogue with the 44 public reference profiles

The public preview now has 44 ingredient families. Import the same reference inventory into the Laravel database using `php artisan db:seed --class=PreviewCatalogueSeeder` in a backed-up staging environment. This is opt-in, not a default seed or a publication command. 122 draft enquiry forms are represented in the source file.

The seeder creates drafts, fills only missing fields in unreviewed drafts, avoids duplicate form records and never overwrites existing approved products or changes publication status. An existing alternate slug for the same name is reported for manual reconciliation. Source URLs, botanical identities and form options are references, not approved commercial specifications. Review actual species, plant parts, grades, packaging, documents, origin, media rights and availability before publishing. Do not publish every candidate automatically.
