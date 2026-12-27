$token = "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"
$databaseId = "437f4e2a-43c5-8116-aeaf-c78f7f29711f"

$events = @(
    @{
        name = "Workshop"
        date = "2026-12-19"
        status = "Planned"
        owner = "Farhan"
        type = "Workshop"
        notes = "A workshop planned for next Saturday. Details to be added."
    },
    @{
        name = "Open Mic"
        date = "2026-12-20"
        status = "Planned"
        owner = "Farhan"
        type = "Open Mic"
        notes = "The day after the workshop, we have an open mic planned."
    },
    @{
        name = "Secret Center"
        date = "2026-12-25"
        status = "Planned"
        owner = "Anisha ji"
        type = "Secret Center"
        notes = "An event called Secret Center happening on 25th December. Anisha ji will be handling this."
    },
    @{
        name = "Poet MUN"
        date = "2027-01-10"
        status = "Planned"
        owner = "Farhan"
        type = "MUN"
        notes = "A MUN with a twist - we will roleplay as poets and writers."
    }
)

foreach ($event in $events) {
    $body = @{
        parent = @{ database_id = $databaseId }
        properties = @{
            "Event Name" = @{ title = @( @{ text = @{ content = $event.name } } ) }
            "Date" = @{ date = @{ start = $event.date } }
            "Status" = @{ select = @{ name = $event.status } }
            "Owner" = @{ select = @{ name = $event.owner } }
            "Event Type" = @{ select = @{ name = $event.type } }
            "Notes" = @{ rich_text = @( @{ text = @{ content = $event.notes } } ) }
        }
    } | ConvertTo-Json -Depth 10
    
    $response = Invoke-RestMethod -Uri "https://api.notion.com/v1/pages" -Method POST -Headers @{"Authorization"="Bearer $token"; "Notion-Version"="2026-03-11"; "Content-Type"="application/json"} -Body $body
    Write-Output ("Created: " + $event.name + " - " + $response.id)
}
