# Tableau Calculated Fields

### fill_rate
```tableau
SUM([sold_units]) / SUM([requested_units])
```

### gross_margin
```tableau
SUM([gross_profit]) / SUM([revenue])
```

### stockout_rate
```tableau
SUM([stockout_day]) / COUNT([stockout_day])
```

### reorder_flag
```tableau
IF [action] = "REORDER" THEN 1 ELSE 0 END
```

### overstock_flag
```tableau
IF [action] = "REVIEW OVERSTOCK" THEN 1 ELSE 0 END
```

### SKU Store Pair Count
```tableau
1
```
