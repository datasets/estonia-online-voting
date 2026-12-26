# Provenance

Retrieved 26 December 2026 with User-Agent `DataHub (+https://datahub.io)`. The robots.txt of www.valimised.ee does not bar these files; opendata.valimised.ee has no robots.txt (404). No login or block. `source-files.csv` lists every file read, with its size and sha256. The files themselves are not kept here: they are 200 MB unpacked, and the office serves them all.

## Licence

The State Electoral Office's open data page, https://www.valimised.ee/en/archive/open-data-estonian-elections, which links the 2013 to 2019 zip files and the open data service: "Open data is bulk-downloadable, in machine-readable XML-format, free of charge, and intended for free use without access restrictions (CC BY 4.0)." It links https://creativecommons.org/licenses/by/4.0/.

The open data service, https://opendata.valimised.ee, for elections since 2021: "Open data is bulk-downloadable in XML-format or CSV-format, free of charge, and intended for free use without access restrictions (CC BY 4.0)."

Both texts are kept here (`open-data-page-en.html`, `open-data-service-text-en.json`, retrieved 23 December 2026). Nothing is taken from the office's page of statistics about internet voting, which states no licence.

## How the numbers are made

- Votes are added up from the candidates: total `K` (parliamentary and European) or `R` (local), and online `E`. Country figures for parties in parliamentary and European elections come from VOTING_RESULT_IN_COUNTIES, which has votes from abroad (`Hääli kokku` or `Ringkond kokku`, and `E-hääled`).
- The build stops unless the parties add up to the office's own count of valid votes, and, in local elections, each party to the office's own total for it. All ten elections do.
- Tallinn is given by city district in parliamentary and European elections; we add the eight districts up. The separate Tallinn file is left out: in 2015 it repeats the districts, and in 2014 it holds only votes from abroad.
- Online voters are the online votes that counted. The 2014 and 2019 files also give a slightly higher number that includes online votes later cancelled by a paper vote (247,232 against 247,041 in March 2019); we do not use it.
- Local lists are whatever is neither a party in the office's national table nor an independent candidate.
- The 2013 to 2019 files do not give the election day, so those six dates are typed into `scripts/build.py`. Later ones come from RESULTS.xml.
- People registered abroad on the 2023 voter list: 84,918, the sum of the `Välisriigid` rows by district in VOTING_RESULT_IN_COUNTIES. In 2015 and 2019 those rows count only the people who voted there.
