# DAX Measures

### Revenue (Sales)
```dax
Revenue = DIVIDE(SUM(Sales[revenue_cents]), 100)
```

### Gross Profit (Sales)
```dax
Gross Profit = DIVIDE(SUM(Sales[gross_profit_cents]), 100)
```

### Gross Margin % (Sales)
```dax
Gross Margin % = DIVIDE([Gross Profit], [Revenue])
```

### Units Sold (Sales)
```dax
Units Sold = SUM(Sales[sold_units])
```

### Requested Units (Sales)
```dax
Requested Units = SUM(Sales[requested_units])
```

### Lost Units (Sales)
```dax
Lost Units = SUM(Sales[lost_units])
```

### Fill Rate % (Sales)
```dax
Fill Rate % = DIVIDE([Units Sold], [Requested Units])
```

### Stockout Days (Sales)
```dax
Stockout Days = SUM(Sales[stockout_day])
```

### Stockout Day Rate (Sales)
```dax
Stockout Day Rate = DIVIDE([Stockout Days], COUNTROWS(Sales))
```

### Daily Records (Sales)
```dax
Daily Records = COUNTROWS(Sales)
```

### Closing Units (Inventory)
```dax
Closing Units = SUM(Inventory[closing_units])
```

### On Order (Inventory)
```dax
On Order = SUM(Inventory[on_order_units])
```

### Recommended Units (Inventory)
```dax
Recommended Units = SUM(Inventory[recommended_order])
```

### SKU Store Pairs (Inventory)
```dax
SKU Store Pairs = COUNTROWS(Inventory)
```

### Reorder Pairs (Inventory)
```dax
Reorder Pairs = CALCULATE(COUNTROWS(Inventory), Inventory[action] = "REORDER")
```

### Overstock Pairs (Inventory)
```dax
Overstock Pairs = CALCULATE(COUNTROWS(Inventory), Inventory[action] = "REVIEW OVERSTOCK")
```

