using System;
using System.Collections.Generic;

namespace Events.EFModel.Entities;

public partial class VwEventRegistrations
{
    public int? RegistrationId { get; set; }

    public int? EventId { get; set; }

    public string? EventName { get; set; }

    public DateOnly? EventDate { get; set; }

    public int? PersonId { get; set; }

    public string? PersonName { get; set; }

    public int? SportId { get; set; }

    public string? SportName { get; set; }

    public DateTime? RegisteredAt { get; set; }
}
