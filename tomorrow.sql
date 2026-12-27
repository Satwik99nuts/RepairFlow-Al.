SELECT tech,slot,customer,status FROM final_schedule JOIN visits USING(customer,day)
WHERE day = (now() AT TIME ZONE 'Asia/Kolkata')::date + 1
ORDER BY tech, slot;
