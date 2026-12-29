import pandas as pd
from sklearn.metrics import mean_squared_error
from statsmodels.tools.eval_measures import rmse
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.arima.model import ARIMA


class ForecastQueries:
    # mode options = ["Day", "Week", "Month"]

    # https://www.geeksforgeeks.org/machine-learning/python-arima-model-for-time-series-forecasting/
    def weekly_forecast(self, mode = "Day"):

        dict = {
            "Week" : {
                "frequency": 'W-MON',
                "order" : 7
                },
            "Month" :{
                "frequency" : 'MS',
                "order" : 12
                },
            "Day":{
                "frequency" : "D",
                "order" : 24
                }
        }

        df = self.history_table.copy()
        df['time_stamp'] = df['time_stamp'].dt.normalize()

        date = df["time_stamp"].dt.weekday if mode == "Week" else df["time_stamp"].dt.day if mode == "Month" else 0

        df['start'] = df['time_stamp'] - pd.to_timedelta(date, unit='D')

        series = df.groupby('start').size().asfreq(dict[mode]["frequency"], fill_value=0)

        model = model = SARIMAX(series['size'], order = (0, 1, 1), seasonal_order =(2, 1, 1, dict[mode]["order"]))

        result = model.fit()
        # show the next 3 period
        forecast = result.predict(start = len(series), end = (len(series)-1) + 3, typ = 'levels').rename('Forecast')

        series['size'].plot(figsize = (12, 5), legend = True)
        forecast.plot(legend = True)
