# SortSmart pickup maps and alerts

Sign in at [SortSmart](https://sortsmart-chalakudy.vercel.app/#/login). An administrator creates worker accounts in People. Public registration creates a household.

## Maps

1. A household records a Handover batch in Ledger and requests pickup. In Collections, choose **Share pickup location**, tap the map or select **Use my location**, check the point and save it. **Edit pickup pin** can remove it again.
2. In **Pickup map**, administrators see open pickups and filter by collector or status. Workers see only their own open assignments. Refresh to see changes. The initial Chalakudy view is a map centre. Only saved points get markers. Exact addresses are never guessed from ward names.
3. **Locate** zooms to a point. **Directions** shares that destination with Google Maps when clicked. Leaflet requests map tiles for the visible area from [OpenStreetMap](https://operations.osmfoundation.org/policies/tiles/). If tiles are unavailable, the address list remains available.
4. Closing or cancelling a pickup deletes its pin. The address snapshot remains in the database for the request. Closed entries omit the address and point in the collection list.

## Staff alerts

In **Alerts** administrators see new pickup requests, cancellations, arrivals and outcomes. Workers see assignments and reassignments. The in-app list shows up to 30 recent changes. Refresh it to get the latest events. External delivery starts off. A notice includes the request number and event, without coordinates or household details.

### Connect one staff account to n8n

1. Confirm permission and provider costs before sending anything. Use a private n8n workspace. Download [email](https://sortsmart-chalakudy.vercel.app/email.json) or [SMS](https://sortsmart-chalakudy.vercel.app/sms.json) from Alerts. Import the desired workflow into n8n. Keep it inactive until configured. If importing for another account, duplicate the workflow with separate credentials.
2. Enter only your own opted-in destination in SortSmart. Leave unwanted channels blank. Saving generates a private key for that staff account. Save it immediately as an n8n **Header Auth** credential with header name **X-Alert-Key**. Select that credential for **Claim** and **Confirm submission** in each workflow. Never paste it into a URL, repository, screenshot or chat. Saving again rotates it and cancels waiting notifications. Saving two blank fields disconnects the account.
3. For email, choose an authorised SMTP credential in **Send email** and replace the invalid sender address with your verified sender. See [n8n Send Email](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.sendemail/).
4. For SMS, **Submit SMS** expects a [compatible private Android SMS Gateway](https://docs.sms-gate.app/getting-started/local-server/) with HTTP Basic Auth. Replace the invalid address with your protected gateway's /message endpoint and choose its credential. Use a trusted encrypted connection. Never expose a phone's port to the public internet. This optional channel requires a gateway and mobile service. Carrier costs may apply. Leave it off if free delivery has not been confirmed.
5. After approval, publish the configured workflow and keep n8n running. The [schedule trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.scheduletrigger/) checks every 15 minutes. Local n8n stops when the computer is off. Vercel still runs the site and collects in-app events. Each channel polls independently, up to five messages per run.
6. Test only with a consenting recipient and an authorised pickup. Check the recipient inbox and the provider logs. A queued event can be superseded by a newer change for the same pickup. Claimed events are withheld from subsequent runs to prevent duplicates. Check the provider before considering manual recovery if an execution failed. Submitted means n8n acknowledged the provider request. It does not prove final delivery. Disabling notifications cannot recall a message already claimed.

The project includes no live credentials. Import tests use a separate n8n profile. No carrier or mailbox delivery was tested. The installed local app needs the v2 migration through start.ps1 or python -m alembic upgrade head in backend. The hosted entry point initialises the new tables on first use.
