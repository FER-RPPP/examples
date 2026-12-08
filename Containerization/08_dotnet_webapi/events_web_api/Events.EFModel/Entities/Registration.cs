using System;
using System.Collections.Generic;

namespace Events.EFModel.Entities;

public partial class Registration
{
    public int Id { get; set; }

    public int PersonId { get; set; }

    public int SportId { get; set; }

    public int EventId { get; set; }

    public DateTime RegisteredAt { get; set; }

    public virtual Event Event { get; set; } = null!;

    public virtual Person Person { get; set; } = null!;

    public virtual Sport Sport { get; set; } = null!;
}
