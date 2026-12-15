import pandas as pd
import panel as pn

pn.extension('tabulator')

df = pd.DataFrame({
    'station': ['Alpha', 'Bravo', 'Charlie', 'Delta', 'Echo', 'Foxtrot', 'Golf', 'Hotel', 'India', 'Juliett', 'Kilo', 'Lima'],
    'region': ['North', 'South', 'North', 'East', 'West', 'South', 'East', 'West', 'North', 'South', 'East', 'West'],
    'output_mw': [12.4, 8.1, 15.0, 9.7, 11.2, 6.3, 14.1, 7.8, 10.5, 13.3, 5.9, 9.2],
    'online': [True, True, False, True, True, False, True, True, False, True, True, True],
})

table = pn.ui.Tabulator(
    df,
    pagination='local',
    page_size=5,
    page_size_options=[5, 10, 25],
    selectable='checkbox',
    show_index=False,
    sizing_mode='stretch_width',
)

pn.ui.Page(title='Stations', main=[table]).servable()
