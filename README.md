# Should he have scored?

Every fan has shouted it at the television after a missed chance. Expected goals models answer with a number, the probability that an average player would score that chance. I wanted to understand how they work, and the easiest way seemed to be building one and comparing it with a professional version. StatsBomb publishes free data for a number of competitions and includes its own xG value for every shot, so there is a proper benchmark to measure against.

The final model is a gradient boosting classifier with eight variables, trained on four European leagues from the 2015/16 season. On World Cup 2022 and Euro 2024, which I kept aside until the end, it gets 87% of the way from a constant guess to StatsBomb's own model, with a 95% interval between 77% and 95%.

![Shot map of the 2022 World Cup final](images/shot_map.png)

*The 2022 World Cup final according to the model, with larger circles for better chances. Penalties are left out, which is why the goals don't add up to 3-3.*

## Results

To compare models I use log loss, rescaled so that 0% is a model giving every shot the same probability and 100% is StatsBomb xG.

| Model | Validation | Test |
|---|---|---|
| Logit with distance and angle | 54% | 53% |
| Logit, adding defenders and goalkeeper | 69% | |
| Logit with all eight variables | 81% | |
| Gradient boosting with all eight variables | 89% | 87% |

Most of the improvement came from the variables. Going from two to eight of them added 27 points to the logit, while replacing the logit with gradient boosting added another 8. I was surprised by the header variable: a single yes/no column was worth roughly as much as the three describing where the defenders and the goalkeeper were standing.

I was also unsure whether something trained on league football from 2015/16 would still work on national teams seven or eight years later, and it did, with almost no loss compared to the validation score. StatsBomb is still better, since 100% falls outside the interval.

## How it was done

The data cover the Premier League, La Liga, Serie A and Ligue 1, without penalties. I split them by date, so the model is always evaluated on matches played after the ones it learned from.

| Sample | Shots | Used for |
|---|---|---|
| Leagues until 29 February 2016 | 26,570 | Training |
| Leagues from 1 March 2016 | 10,918 | Choosing variables and model |
| World Cup 2022 and Euro 2024 | 2,734 | Final test, run once |

Once the choices were made, I refitted the model on all the league data and ran it on the two tournaments. The eight variables are distance, angle, number of defenders between the ball and the goal, distance of the goalkeeper from the shooter, distance of the goalkeeper from the line between ball and goal, and whether the shot was a header, taken under pressure or hit first time.

I don't report accuracy because only about one shot in ten is a goal, so a model that always predicts "no goal" would be right around 90% of the time while being useless. The interval on the test result comes from resampling whole matches, given that shots from the same match are related to each other.

There are a few things to keep in mind when reading the numbers. The training data come from a single season of men's football, and the settings of the boosting model were picked on the validation set, which makes the 89% a bit generous. The interval also says how much the result depends on the matches in the two tournaments, but it doesn't capture what would happen with different training data.

## Running it

```bash
pip install -r requirements.txt
python scripts/build_shots.py
jupyter lab
```

The script downloads the matches from StatsBomb and builds the dataset, which I haven't uploaded here. After that the notebooks can be run in order, from `01_logit` to `03_final_test`.

## Data

The data come from [StatsBomb open data](https://github.com/statsbomb/open-data).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/hudl-statsbomb-logo-reversed.png">
  <img src="images/hudl-statsbomb-logo-default.png" alt="Hudl Statsbomb" width="240">
</picture>
