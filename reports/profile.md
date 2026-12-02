# Online Retail II - Data Profile

## Overview

- Rows: **1,067,371**
- Date range: **2009-12-01 07:45:00** to **2011-12-09 12:50:00**
- Distinct invoices: **53,628**
- Distinct customers: **5,942**
- Distinct stock codes: **5,305**

## Data quality

- Missing customer_id: **22.77%**
- Cancellation invoices (invoice_no starts with C): **1.83%**
- Return rows (quantity < 0): **2.15%**
- Zero or negative unit price: **0.58%**

## Revenue

- Positive sales (exclude cancellations/returns/zero price): **20,972,594.57**
- Cancellation amount: **-1,526,667.86**
- Return amount (excluding cancellations): **0.00**
- Net revenue (all rows, including negative adjustments): **19,287,250.57**

## Top countries by revenue

| Country | Rows | Revenue |
|---|---:|---:|
| United Kingdom | 981,330 | 16,382,583.90 |
| EIRE | 17,866 | 615,519.55 |
| Netherlands | 5,140 | 548,524.95 |
| Germany | 17,624 | 417,988.56 |
| France | 14,330 | 328,191.80 |
| Australia | 1,913 | 167,129.07 |
| Switzerland | 3,189 | 99,728.76 |
| Spain | 3,811 | 91,859.48 |
| Sweden | 1,364 | 87,809.42 |
| Denmark | 817 | 65,741.09 |

## Notes for analysis

- `revenue = quantity * unit_price` is the raw line amount, not net revenue.
- Cancellations and returns should be excluded or handled explicitly.
- Missing `customer_id` rows cannot be used for customer-level analysis.
- The two source sheets cover 2009-2010 and 2010-2011.
