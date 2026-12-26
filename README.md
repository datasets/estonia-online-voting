Estonians can vote online or on paper, and the two groups choose differently. In the 2023 parliamentary election the Reform Party took 42% of online votes and 20% of paper votes. EKRE, the Conservative People's Party, came first on paper with 24% and fifth online with 9%. This dataset has online and paper votes for every party and municipality in the ten national and local elections from October 2013 to October 2025.

## What stands out

- **Online and paper voters had different favourites in the last three parliamentary elections.** Reform led online in 2015, 2019 and 2023, and won all three. Centre led on paper in 2015 and 2019, and EKRE in 2023.
- **Online votes passed half of the total once, in March 2023, at 51%.** They were 21% in the 2013 local elections and 46% in the 2025 ones.
- **Centre's voters moved online late.** Its online share went from 9% of its votes in 2015 to 31% in 2023, while Reform's went from 42% to 68%.
- **Place matters as much as party.** In the 2025 local elections 63% of votes in Harku, next to Tallinn, were cast online. In Narva, on the Russian border, it was 25%. Even there, 60% of Reform's 154 votes came in online.

## Data

- `data/votes-by-party.csv`: online and paper votes for each party across the country, and its share of each.
- `data/votes-by-municipality.csv`: online and paper votes in each municipality.
- `data/votes-by-municipality-and-party.csv`: the same for each party in each municipality.
- `data/elections.csv`: voters, turnout and online voters at each election.

## Caveats

- **This does not show who would have won without online voting.** People choose how to vote, and online voters could have voted on paper.
- **Compare elections of the same kind.** Only citizens vote for parliament. In local elections some residents without Estonian citizenship vote too, and local lists take about a quarter of the votes.
- **Turnout before and after 2023 is not comparable.** The voter list for that election included 85,000 people registered abroad; earlier parliamentary lists did not.
- **Municipalities add up to a little less than the country** in parliamentary and European elections. Votes from abroad and, since 2023, paper votes cast outside the home district are not assigned to a municipality.
- **Municipal borders changed in 2017**, when 213 municipalities became 79. A few names are the same but the area is not.
- **Party names are ours, in English.** Isamaa appears under one name throughout; until 2017 the source calls it Isamaa ja Res Publica Liit. In 2023 the United Left Party's figures are for its list.
- A paper vote cancels an online one, and only counted votes are here.

## Source and licence

State Electoral Office of Estonia, open data on elections: [2013 to 2019](https://www.valimised.ee/en/archive/open-data-estonian-elections) and [since 2021](https://opendata.valimised.ee/en), retrieved 26 December 2026. The office publishes it for free use under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We added up the votes for each candidate. Please credit the State Electoral Office of Estonia.

## Upkeep

Updated monthly: a job checks the source and adds an election about two weeks after voting, once all votes are counted. The next is the parliamentary election in March 2027. Figures quoted here are from December 2026.
